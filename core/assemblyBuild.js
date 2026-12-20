// 装配级重建核心
// 把「三视图 → 一坨网格」升级成「装配图 → 一棵零件树」。
//
// 相比 viewer 里内联的旧三视图实现，这一版多了四件事：
//   1. 每个零件带自己的包围盒、体积、装配位置，能单独拿出来做拆解和定位
//   2. 尺寸标定：可以按真实长度重建，不再把高度硬定成 1
//   3. 说明书序列解析：从多张装配步骤图反推零件清单和装配依赖
//   4. 拆解顺序由装配依赖决定，后装的先拆，而不是简单按离中心的距离弹开
//
// 坐标约定（跟原实现一致）：
//   网格轴 x 向右，y 向里（纵深），z 向上；输出到 three 时换成 (x, z, y)，y 朝上。
//   正视：画面右 +x，画面上 +z
//   侧视：从 +x 看，画面右 +y，画面上 +z
//   俯视：从 +z 看，画面右 +x，画面下 -y

// ==================== 基础工具 ====================

export function medianOf(values) {
  if (!values.length) return 255;
  const a = Float32Array.from(values);
  a.sort();
  return a[a.length >> 1];
}

// 把一个通道量化成 3 bit，用来判断两块颜色算不算同一种。
// 说明书里同一零件在不同步骤可能差一两个色阶，量化后能对上。
function tintKey(r, g, b) {
  return (r >> 5) * 64 + (g >> 5) * 8 + (b >> 5);
}

// ==================== 1. 图片像素 → 前景掩膜 + 色块 ====================

/**
 * 纯函数版本，输入 RGBA 像素，输出掩膜、色块和包围盒。
 * 浏览器里由调用方先把图 drawImage 到 canvas 再 getImageData 传进来，
 * 这样整个分区逻辑不依赖 DOM，方便在 node 里跑单测。
 */
export function analyzePixels(data, w, h, opts = {}) {
  const tol = opts.colorTolerance ?? 16;
  const minArea = Math.max(
    opts.minArea ?? 40,
    Math.round(w * h * (opts.minAreaRatio ?? 0.0006))
  );

  // 四角取中位色当背景，比取平均色抗噪
  const samples = [[], [], []];
  for (const [x0, y0] of [[0, 0], [w - 10, 0], [0, h - 10], [w - 10, h - 10]]) {
    for (let y = y0; y < y0 + 10; y++) {
      for (let x = x0; x < x0 + 10; x++) {
        if (x < 0 || y < 0 || x >= w || y >= h) continue;
        const p = (y * w + x) * 4;
        samples[0].push(data[p]);
        samples[1].push(data[p + 1]);
        samples[2].push(data[p + 2]);
      }
    }
  }
  const bg = samples.map(medianOf);

  const total = w * h;
  const mask = new Uint8Array(total);
  let fg = 0;
  for (let i = 0, p = 0; i < total; i++, p += 4) {
    const md = Math.max(
      Math.abs(data[p] - bg[0]),
      Math.abs(data[p + 1] - bg[1]),
      Math.abs(data[p + 2] - bg[2])
    );
    if (md > tol) {
      mask[i] = 1;
      fg++;
    }
  }
  if (fg < total * 0.002) throw new Error("这张图几乎没有主体，检查背景是不是纯色");
  if (fg > total * 0.97) throw new Error("这张图整张都被判成主体，背景要纯色");

  // 同色 + 8 邻接做连通域，一个连通域就是一个色块候选
  const tint = new Int32Array(total);
  for (let i = 0, p = 0; i < total; i++, p += 4) tint[i] = tintKey(data[p], data[p + 1], data[p + 2]);

  const label = new Int32Array(total).fill(-1);
  const raw = [];
  const stack = [];
  for (let i = 0; i < total; i++) {
    if (!mask[i] || label[i] >= 0) continue;
    const id = raw.length;
    const r = {
      id, tint: tint[i],
      minX: w, minY: h, maxX: 0, maxY: 0,
      area: 0, sr: 0, sg: 0, sb: 0, seed: i
    };
    label[i] = id;
    stack.push(i);
    while (stack.length) {
      const p = stack.pop();
      const x = p % w;
      const y = (p - x) / w;
      r.area++;
      if (x < r.minX) r.minX = x;
      if (x > r.maxX) r.maxX = x;
      if (y < r.minY) r.minY = y;
      if (y > r.maxY) r.maxY = y;
      const q = p * 4;
      r.sr += data[q];
      r.sg += data[q + 1];
      r.sb += data[q + 2];
      for (let dy = -1; dy <= 1; dy++) {
        for (let dx = -1; dx <= 1; dx++) {
          if (!dx && !dy) continue;
          const nx2 = x + dx;
          const ny2 = y + dy;
          if (nx2 < 0 || ny2 < 0 || nx2 >= w || ny2 >= h) continue;
          const n = ny2 * w + nx2;
          if (mask[n] && label[n] < 0 && tint[n] === tint[p]) {
            label[n] = id;
            stack.push(n);
          }
        }
      }
    }
    raw.push(r);
  }

  const regions = raw.filter((r) => r.area >= minArea);
  const keep = new Set(regions.map((r) => r.id));

  const box = { minX: w, minY: h, maxX: 0, maxY: 0 };
  for (let i = 0; i < total; i++) {
    if (!mask[i]) continue;
    // 小碎块不参与整体包围盒，否则一个噪点会把视野撑大
    if (!keep.has(label[i]) && label[i] >= 0) continue;
    const x = i % w;
    const y = (i - x) / w;
    if (x < box.minX) box.minX = x;
    if (x > box.maxX) box.maxX = x;
    if (y < box.minY) box.minY = y;
    if (y > box.maxY) box.maxY = y;
  }
  if (box.maxX < box.minX) throw new Error("没找到有效色块");

  for (const r of regions) {
    r.avg = [r.sr / r.area, r.sg / r.area, r.sb / r.area];
    r.cx = (r.minX + r.maxX) / 2;
    r.cy = (r.minY + r.maxY) / 2;
  }

  return { w, h, mask, label, regions, box, bg, foreground: fg };
}

// 在视图里按整体包围盒的归一化坐标 (u,v) 取样，返回色块 id，背景返回 -1
export function sampleView(A, u, v) {
  const bw = A.box.maxX - A.box.minX + 1;
  const bh = A.box.maxY - A.box.minY + 1;
  let x = Math.floor(A.box.minX + u * bw);
  let y = Math.floor(A.box.minY + v * bh);
  if (x < A.box.minX) x = A.box.minX;
  if (x > A.box.maxX) x = A.box.maxX;
  if (y < A.box.minY) y = A.box.minY;
  if (y > A.box.maxY) y = A.box.maxY;
  const p = y * A.w + x;
  return A.mask[p] ? A.label[p] : -1;
}

// ==================== 2. 尺寸标定 ====================

/**
 * 把「按视图比例得到的相对尺寸」和「用户给的真实长度」合成绝对尺寸。
 * real 里只要有一个轴给了值，就能定出整体比例；三个轴都给就是完整标定。
 *
 * @param {{x:number,y:number,z:number}} ratio 相对尺寸，通常 z 归一化为 1
 * @param {{x?:number,y?:number,z?:number,unit?:string}} real 真实长度，单位必须一致
 */
export function resolveSpans(ratio, real = {}) {
  const order = ["x", "z", "y"]; // 优先用宽度定比例，其次高度，最后纵深
  let k = null;
  let anchor = null;
  for (const ax of order) {
    if (Number.isFinite(real[ax]) && real[ax] > 0 && ratio[ax] > 0) {
      k = real[ax] / ratio[ax];
      anchor = ax;
      break;
    }
  }
  const calibrated = k !== null;
  if (!calibrated) k = 1;

  const out = {
    x: ratio.x * k,
    y: ratio.y * k,
    z: ratio.z * k,
    calibrated,
    anchor,
    unit: real.unit || "unit"
  };
  // 用户三个轴都给了，就以用户值为准，比例只用来定网格
  for (const ax of ["x", "y", "z"]) {
    if (Number.isFinite(real[ax]) && real[ax] > 0) out[ax] = real[ax];
  }
  return out;
}

/** 图上两点标定：返回「一个像素对应多少真实长度」 */
export function scaleFromTwoPoints(p1, p2, realLength) {
  const px = Math.hypot(p2[0] - p1[0], p2[1] - p1[1]);
  if (px <= 0 || !(realLength > 0)) return null;
  return realLength / px;
}

/** 按最小可辨特征决定网格分辨率，替代原来写死的 res=40 */
export function resolutionFor(spans, minFeature) {
  const longest = Math.max(spans.x, spans.y, spans.z);
  if (!(minFeature > 0)) return 40;
  const cells = Math.round(longest / minFeature);
  return Math.min(160, Math.max(16, cells));
}

// ==================== 3. 体素 → 矩形面（greedy meshing）====================

// 网格轴 (x,y,z) 换成 three 的 (x,z,y)
const AXIS_MAP = [0, 2, 1];

function getVox(vox, nx, ny, c) {
  return vox[(c[2] * ny + c[1]) * nx + c[0]];
}

function pushQuad(out, id, axis, dir, s, a, b, w, h) {
  const plane = dir > 0 ? s + 1 : s;
  const ua = (axis + 1) % 3;
  const va = (axis + 2) % 3;
  const corners = [[a, b], [a + w, b], [a + w, b + h], [a, b + h]];
  const pts = corners.map(([ca, cb]) => {
    const g = [0, 0, 0];
    g[axis] = plane;
    g[ua] = ca;
    g[va] = cb;
    return [g[0], g[2], g[1]];
  });

  // 让法线朝外，不然后面算法线会反
  const e1 = [pts[1][0] - pts[0][0], pts[1][1] - pts[0][1], pts[1][2] - pts[0][2]];
  const e2 = [pts[2][0] - pts[0][0], pts[2][1] - pts[0][1], pts[2][2] - pts[0][2]];
  const nrm = [
    e1[1] * e2[2] - e1[2] * e2[1],
    e1[2] * e2[0] - e1[0] * e2[2],
    e1[0] * e2[1] - e1[1] * e2[0]
  ];
  const want = [0, 0, 0];
  want[AXIS_MAP[axis]] = dir;
  if (nrm[0] * want[0] + nrm[1] * want[1] + nrm[2] * want[2] < 0) pts.reverse();

  let bucket = out.get(id);
  if (!bucket) {
    bucket = {
      pos: [], idx: [], quads: 0,
      min: [Infinity, Infinity, Infinity],
      max: [-Infinity, -Infinity, -Infinity]
    };
    out.set(id, bucket);
  }
  const base = bucket.pos.length / 3;
  for (const p of pts) {
    bucket.pos.push(p[0], p[1], p[2]);
    for (let k = 0; k < 3; k++) {
      if (p[k] < bucket.min[k]) bucket.min[k] = p[k];
      if (p[k] > bucket.max[k]) bucket.max[k] = p[k];
    }
  }
  bucket.idx.push(base, base + 1, base + 2, base, base + 2, base + 3);
  bucket.quads++;
}

/**
 * 体素数组 → 每个 id 的矩形面集合。
 * 只保留暴露在外的面，同一平面上同 id 的相邻格子合并成一个大矩形。
 * 不合并的话 40 格网格的表面积会有几万面，卡通线稿全是碎线。
 */
export function facesFromVoxels(vox, nx, ny, nz) {
  const dims = [nx, ny, nz];
  const out = new Map();
  const mask = new Int32Array(Math.max(nx * ny, ny * nz, nz * nx));
  const c = [0, 0, 0];

  for (let axis = 0; axis < 3; axis++) {
    const u = (axis + 1) % 3;
    const v = (axis + 2) % 3;
    const nu = dims[u];
    const nv = dims[v];
    const ns = dims[axis];

    for (let dir = -1; dir <= 1; dir += 2) {
      for (let s = 0; s < ns; s++) {
        mask.fill(0, 0, nu * nv);
        let any = false;
        for (let b = 0; b < nv; b++) {
          for (let a = 0; a < nu; a++) {
            c[axis] = s;
            c[u] = a;
            c[v] = b;
            const cur = getVox(vox, nx, ny, c);
            if (!cur) continue;
            const s2 = s + dir;
            let nb = 0;
            if (s2 >= 0 && s2 < ns) {
              c[axis] = s2;
              nb = getVox(vox, nx, ny, c);
            }
            if (nb === cur) continue; // 邻居是同一个零件，这个面在内部
            mask[b * nu + a] = cur;
            any = true;
          }
        }
        if (!any) continue;

        for (let b = 0; b < nv; b++) {
          let a = 0;
          while (a < nu) {
            const id = mask[b * nu + a];
            if (!id) { a++; continue; }
            let w = 1;
            while (a + w < nu && mask[b * nu + a + w] === id) w++;
            let h = 1;
            outer: while (b + h < nv) {
              for (let k = 0; k < w; k++) {
                if (mask[(b + h) * nu + a + k] !== id) break outer;
              }
              h++;
            }
            for (let k = 0; k < h; k++) {
              for (let j = 0; j < w; j++) mask[(b + k) * nu + a + j] = 0;
            }
            pushQuad(out, id, axis, dir, s, a, b, w, h);
            a += w;
          }
        }
      }
    }
  }
  return out;
}

// ==================== 4. 三视图 → 零件树 ====================

/**
 * @param front,side,top 三张图经 analyzePixels 得到的结果
 * @param opts.res 沿最长边的格子数；opts.realSpans 真实尺寸；opts.targetSize 输出到场景的整体尺寸
 * @returns {{parts:Array, stats:object, warnings:string[]}}
 */
export function hullParts(front, side, top, opts = {}) {
  const warnings = [];
  const F = front, S = side, T = top;

  const fw = F.box.maxX - F.box.minX + 1;
  const fh = F.box.maxY - F.box.minY + 1;
  const sw = S.box.maxX - S.box.minX + 1;
  const sh = S.box.maxY - S.box.minY + 1;
  const tw = T.box.maxX - T.box.minX + 1;
  const th = T.box.maxY - T.box.minY + 1;

  // 相对尺寸：高度归一化成 1，宽由正视图定，深由侧视图定
  const ratio = { x: Math.max(0.2, fw / fh), y: Math.max(0.2, sw / sh), z: 1 };
  const spans = resolveSpans(ratio, opts.realSpans || {});

  // 用俯视图的宽深比交叉校验，差太多说明三张图不是同一比例
  const topRatio = tw / th;
  const expectRatio = ratio.x / ratio.y;
  const dev = Math.abs(topRatio - expectRatio) / Math.max(expectRatio, 1e-6);
  if (dev > 0.35) {
    warnings.push(
      "俯视图宽深比 " + topRatio.toFixed(2) + " 与正侧视图推出的 " +
      expectRatio.toFixed(2) + " 相差 " + Math.round(dev * 100) + "%，模型可能被拉伸"
    );
  }

  // 网格分辨率：有最小特征尺寸就按它算，否则用固定 res
  const res = opts.minFeature > 0
    ? resolutionFor(spans, opts.minFeature)
    : (opts.res ?? 40);

  const maxSpan = Math.max(spans.x, spans.y, spans.z);
  const cell = maxSpan / res;
  const nx = Math.max(6, Math.round(spans.x / cell));
  const ny = Math.max(6, Math.round(spans.y / cell));
  const nz = Math.max(6, Math.round(spans.z / cell));

  const vox = new Int32Array(nx * ny * nz);
  const sideCol = new Int32Array(ny);
  let filled = 0;

  for (let iz = 0; iz < nz; iz++) {
    const zv = 1 - (iz + 0.5) / nz; // 正视图里 z 向上，v 向下
    for (let iy = 0; iy < ny; iy++) {
      // 侧视图从 +x 看，画面右 = +y
      sideCol[iy] = sampleView(S, (iy + 0.5) / ny, zv);
    }
    for (let ix = 0; ix < nx; ix++) {
      const xv = (ix + 0.5) / nx;
      const pid = sampleView(F, xv, zv);
      if (pid < 0) continue;
      for (let iy = 0; iy < ny; iy++) {
        if (sideCol[iy] < 0) continue;
        // 俯视图画面下 = -y，所以取样时纵坐标用 1-y
        if (sampleView(T, xv, 1 - (iy + 0.5) / ny) < 0) continue;
        vox[(iz * ny + iy) * nx + ix] = pid + 1;
        filled++;
      }
    }
  }

  if (filled < nx * ny * nz * 0.002) {
    throw new Error("三张图几乎没有公共部分，检查是不是同一件东西、方向对不对");
  }

  // 同一个正面色块可能投出几块不相连的实体（左右两条腿），按体素连通性拆成独立零件
  const partOf = new Int32Array(vox.length);
  const regionOf = [];
  const vol = [];
  const queue = [];
  for (let i = 0; i < vox.length; i++) {
    if (!vox[i] || partOf[i]) continue;
    const rid = vox[i];
    const nid = regionOf.length + 1;
    regionOf.push(rid - 1);
    let count = 0;
    partOf[i] = nid;
    queue.push(i);
    while (queue.length) {
      const p = queue.pop();
      count++;
      const px = p % nx;
      const py = Math.floor(p / nx) % ny;
      const pz = Math.floor(p / (nx * ny));
      const push = (q) => {
        if (vox[q] === rid && !partOf[q]) {
          partOf[q] = nid;
          queue.push(q);
        }
      };
      if (px > 0) push(p - 1);
      if (px < nx - 1) push(p + 1);
      if (py > 0) push(p - nx);
      if (py < ny - 1) push(p + nx);
      if (pz > 0) push(p - nx * ny);
      if (pz < nz - 1) push(p + nx * ny);
    }
    vol.push(count);
  }

  // 去掉太小的碎块，它们多半是抗锯齿吃出来的
  const minVol = Math.max(6, filled * 0.002);
  for (let i = 0; i < partOf.length; i++) {
    if (partOf[i] && vol[partOf[i] - 1] < minVol) partOf[i] = 0;
  }

  const buckets = facesFromVoxels(partOf, nx, ny, nz);

  // 整体居中，输出到场景统一尺寸
  const cx = (nx * cell) / 2;
  const cy = (nz * cell) / 2;
  const outScale = (opts.targetSize ?? 4.2) / Math.max(nx * cell, ny * cell, nz * cell);
  // 真实尺寸换算：一个格子对应多少物理长度
  const perCell = maxSpan / res;

  const parts = [];
  for (const [id, b] of buckets) {
    if (b.quads < 2) continue;
    parts.push({ id, b, voxelCount: vol[id - 1] || 0 });
  }
  parts.sort((p, q) => q.voxelCount - p.voxelCount);

  const items = parts.map((p, i) => {
    const pos = new Float32Array(p.b.pos.length);
    for (let k = 0; k < p.b.pos.length; k += 3) {
      pos[k] = (p.b.pos[k] * cell - cx) * outScale;
      pos[k + 1] = p.b.pos[k + 1] * cell * outScale;
      pos[k + 2] = (p.b.pos[k + 2] * cell - cy) * outScale;
    }

    // 零件在归一化空间里的包围盒，用来做装配中心和拆解方向
    const bw = p.b.max[0] - p.b.min[0];
    const bh = p.b.max[1] - p.b.min[1];
    const bd = p.b.max[2] - p.b.min[2];

    const reg = F.regions.find((r) => r.id === regionOf[p.id - 1]);
    let color = null;
    if (reg) {
      const rgb = [reg.avg[0] / 255, reg.avg[1] / 255, reg.avg[2] / 255];
      const mx = Math.max(...rgb), mn = Math.min(...rgb);
      const sat = mx === 0 ? 0 : (mx - mn) / mx;
      const light = (mx + mn) / 2;
      // 饱和度够高才用原图色，灰阶图统一走项目调色板
      if (sat >= 0.2 && light > 0.22 && light < 0.9) {
        color = [rgb[0], rgb[1], rgb[2]];
      }
    }

    return {
      name: "Part_" + String(i + 1).padStart(2, "0"),
      pos,
      idx: Uint32Array.from(p.b.idx),
      quads: p.b.quads,
      vcolor: color,
      voxelCount: p.voxelCount,
      // 局部包围盒（世界单位，跟输出尺寸同一套）
      bbox: {
        min: [(p.b.min[0] * cell - cx) * outScale, p.b.min[1] * cell * outScale, (p.b.min[2] * cell - cy) * outScale],
        max: [(p.b.max[0] * cell - cx) * outScale, p.b.max[1] * cell * outScale, (p.b.max[2] * cell - cy) * outScale]
      },
      // 真实物理尺寸（毫米或用户单位），按格子数 × 单格物理长度
      size: [bw * perCell, bh * perCell, bd * perCell],
      center: [
        ((p.b.min[0] + p.b.max[0]) / 2 * cell - cx) * outScale,
        ((p.b.min[1] + p.b.max[1]) / 2) * cell * outScale,
        ((p.b.min[2] + p.b.max[2]) / 2 * cell - cy) * outScale
      ]
    };
  });

  const stats = {
    grid: [nx, ny, nz],
    res,
    cell: perCell,
    voxels: filled,
    parts: items.length,
    quads: items.reduce((s, it) => s + it.quads, 0),
    spans,
    calibrated: spans.calibrated
  };

  return { parts: items, stats, warnings };
}

// ==================== 5. 说明书步骤图 → 装配依赖 ====================

// 两个色块的包围盒重叠程度，用来判断跨步骤是不是同一个零件
function boxIoU(a, b) {
  const ix = Math.max(0, Math.min(a.maxX, b.maxX) - Math.max(a.minX, b.minX) + 1);
  const iy = Math.max(0, Math.min(a.maxY, b.maxY) - Math.max(a.minY, b.minY) + 1);
  const inter = ix * iy;
  const ua = (a.maxX - a.minX + 1) * (a.maxY - a.minY + 1);
  const ub = (b.maxX - b.minX + 1) * (b.maxY - b.minY + 1);
  return inter / Math.max(1, ua + ub - inter);
}

/**
 * 把多张装配步骤图解析成一棵零件清单 + 装配依赖。
 *
 * 说明书图的特点：每往后一步，画面上多出一个新零件，之前装好的零件位置不变。
 * 所以「相邻两步的色块差异」就是「这一步新装了谁」。
 *
 * @param sheets analyzePixels 的结果数组，按步骤顺序
 * @param opts.iouThreshold 跨步匹配阈值
 */
// 两个包围盒之间的最短间隙（像素）。重叠时返回 0。
function boxGap(a, b) {
  const dx = Math.max(0, Math.max(a.minX - b.maxX, b.minX - a.maxX));
  const dy = Math.max(0, Math.max(a.minY - b.maxY, b.minY - a.maxY));
  return Math.hypot(dx, dy);
}

/**
 * 一张图里的色块 → 零件候选。
 *
 * 一个连通色块就是一个候选，不做同色聚类。原因是同色零件（说明书里左右两根
 * 对称立柱、或者全图共用的描边色）在空间上并不相连，聚类会把它们黏成一坨。
 * 反而需要处理的是另一半：一个零件的填充块和它外面那圈描边，包围盒几乎重合、
 * 面积差一个数量级，必须并回一个，否则一个零件会被算成两个。
 */
function buildCandidates(A) {
  const cands = A.regions.map((r) => ({
    tint: r.tint,
    regions: [r],
    area: r.area,
    minX: r.minX, minY: r.minY, maxX: r.maxX, maxY: r.maxY,
    sr: r.sr, sg: r.sg, sb: r.sb,
    avg: r.avg,
    partId: null
  }));

  // 描边吸收：大块吃掉与它同框的细边
  const alive = cands.slice().sort((a, b) => b.area - a.area);
  const dead = new Set();
  for (let i = 0; i < alive.length; i++) {
    const a = alive[i];
    if (dead.has(a)) continue;
    for (let j = i + 1; j < alive.length; j++) {
      const b = alive[j];
      if (dead.has(b)) continue;
      const iou = boxIoU(a, b);
      const ratio = Math.min(a.area, b.area) / Math.max(a.area, b.area);
      if (iou > 0.65 && ratio < 0.35) {
        for (const r of b.regions) a.regions.push(r);
        dead.add(b);
      }
    }
  }

  const merged = alive.filter((c) => !dead.has(c));

  // 剩下的大框要丢掉。典型情况是描边色全图共用，几个零件的描边连成一整条，
  // 包围盒撑满画面，但实体面积只占百分之几，而且它内部还包着别的零件。
  // 注意反例：整张图就是纯线稿（没有填色），那每个零件的轮廓都是这种"细框"，
  // 这时一个都不能丢，否则全图零件归零。
  const surviving = filterFrames(merged);

  const regionOwner = new Map();
  for (const c of surviving) {
    for (const r of c.regions) regionOwner.set(r.id, c);
  }

  surviving.sort((a, b) => b.area - a.area);
  return { cands: surviving, regionOwner };
}

function filterFrames(list) {
  const cx = (c) => (c.minX + c.maxX) / 2;
  const cy = (c) => (c.minY + c.maxY) / 2;
  const keep = [];
  for (const c of list) {
    const bw = c.maxX - c.minX + 1;
    const bh = c.maxY - c.minY + 1;
    const fill = c.area / Math.max(1, bw * bh);
    let isFrame = false;
    if (fill < 0.25) {
      for (const o of list) {
        if (o === c) continue;
        if (cx(o) > c.minX && cx(o) < c.maxX && cy(o) > c.minY && cy(o) < c.maxY) {
          isFrame = true;
          break;
        }
      }
    }
    if (!isFrame) keep.push(c);
  }
  return keep.length ? keep : list;
}

const NEIGHBORS = [[1, 0], [-1, 0], [0, 1], [0, -1]];

/**
 * 把多张装配步骤图解析成零件清单 + 装配依赖。
 *
 * 说明书图的信息结构是时序而非投影：每往后一步，画面上多出一个新零件，
 * 之前装好的零件位置不动。所以「这一步和上一步的差集」就是「这一步新装了谁」，
 * 而新零件的支撑件，就是它在图上挨着的那个已经存在的零件。
 *
 * @param sheets analyzePixels 的结果数组，按步骤顺序
 */
export function parseSteps(sheets, opts = {}) {
  const iouT = opts.iouThreshold ?? 0.25;
  const warnings = [];
  const parts = [];
  const stepLog = [];

  const perSheet = sheets.map((A) => buildCandidates(A));

  let prev = [];
  perSheet.forEach((sh, t) => {
    const used = new Set();
    const added = [];
    const present = [];
    const candOf = new Map(); // partId -> 本步的候选

    for (const c of sh.cands) {
      let best = null;
      let bestIou = 0;
      for (let i = 0; i < prev.length; i++) {
        if (used.has(i)) continue;
        const iou = boxIoU(c, prev[i].cand);
        if (iou > bestIou) { bestIou = iou; best = i; }
      }

      let pid;
      if (best !== null && bestIou >= iouT) {
        used.add(best);
        pid = prev[best].partId;
        parts[pid].lastStep = t;
      } else {
        pid = parts.length;
        parts.push({
          id: pid,
          name: "P" + String(pid + 1).padStart(2, "0"),
          firstStep: t,
          lastStep: t,
          tint: c.tint,
          color: c.avg,
          area: c.area,
          box: { minX: c.minX, minY: c.minY, maxX: c.maxX, maxY: c.maxY },
          parent: null,
          depth: 0
        });
        added.push(pid);
      }

      c.partId = pid;
      if (c.area > (parts[pid].area || 0)) parts[pid].area = c.area;
      candOf.set(pid, c);
      present.push(pid);
    }

    // 依赖：这一步新出现的零件，挂到"更早就已经在场"的零件上
    for (const pid of added) {
      if (t === 0) continue;
      const cand = candOf.get(pid);
      const others = present
        .filter((q) => q !== pid && parts[q].firstStep < t)
        .map((q) => candOf.get(q))
        .filter(Boolean);
      const support = findSupport(sheets[t], cand, others, sh.regionOwner);
      if (support && support.partId != null) {
        parts[pid].parent = support.partId;
        parts[pid].supportStep = t;
      } else {
        warnings.push("第 " + (t + 1) + " 步的 " + parts[pid].name +
          " 没找到支撑件，按独立根处理");
      }
    }

    stepLog.push({ index: t, added, present: [...new Set(present)] });
    prev = [...candOf.entries()].map(([partId, cand]) => ({ partId, cand }));
  });

  // 依赖边统一从 parent 导出，保证跟匹配结果一致
  const edges = [];
  for (const p of parts) {
    if (p.parent != null) {
      edges.push({ from: p.parent, to: p.id, step: p.supportStep, reason: "contact" });
    }
  }

  // 装配层级：从根往下数几步
  for (const p of parts) {
    let d = 0;
    let cur = p;
    const seen = new Set([p.id]);
    while (cur && cur.parent != null && !seen.has(cur.parent)) {
      seen.add(cur.parent);
      d++;
      cur = parts[cur.parent];
    }
    p.depth = d;
  }

  return {
    parts,
    steps: stepLog,
    edges,
    warnings,
    summary: {
      steps: sheets.length,
      parts: parts.length,
      roots: parts.filter((p) => p.parent == null).length
    }
  };
}

/**
 * 找新零件的支撑件：看它在图上贴着哪个已经装好的零件。
 * 先看像素四邻域接触，接触不到就退回包围盒最近邻，
 * 因为说明书里零件之间常隔着一圈描边空白，纯邻接会全部失效。
 */
function findSupport(A, cand, others, regionOwner) {
  if (!others.length) return null;
  const otherSet = new Set(others);

  const counts = new Map();
  for (const r of cand.regions) {
    const x0 = Math.max(0, r.minX - 3);
    const x1 = Math.min(A.w - 1, r.maxX + 3);
    const y0 = Math.max(0, r.minY - 3);
    const y1 = Math.min(A.h - 1, r.maxY + 3);
    for (let y = y0; y <= y1; y++) {
      for (let x = x0; x <= x1; x++) {
        const i = y * A.w + x;
        if (!A.mask[i]) continue;
        if (regionOwner.get(A.label[i]) !== cand) continue;
        for (const [dx, dy] of NEIGHBORS) {
          const nx2 = x + dx;
          const ny2 = y + dy;
          if (nx2 < 0 || ny2 < 0 || nx2 >= A.w || ny2 >= A.h) continue;
          const j = ny2 * A.w + nx2;
          if (!A.mask[j]) continue;
          const rc = regionOwner.get(A.label[j]);
          if (!rc || rc === cand || !otherSet.has(rc)) continue;
          counts.set(rc, (counts.get(rc) || 0) + 1);
        }
      }
    }
  }

  let best = null;
  let bestCount = 0;
  for (const [c, n] of counts) {
    if (n > bestCount) { bestCount = n; best = c; }
  }
  if (best) return best;

  // 兜底：包围盒最近邻，间隙超过画面对角线 15% 就当没接触
  const limit = Math.hypot(A.w, A.h) * 0.15;
  let near = null;
  let nearGap = Infinity;
  for (const c of others) {
    const g = boxGap(cand, c);
    if (g < nearGap && g <= limit) { nearGap = g; near = c; }
  }
  return near;
}

// ==================== 6. 拆解顺序 ====================

/**
 * 按装配依赖反推拆解顺序：后装的先拆，同一层里体积大的先走。
 * 原实现是「按离中心的距离依次弹开」，遇到不对称结构会乱序。
 *
 * 顺序按「离装配根的距离」排，离根越远越晚装，也就越先拆。
 * 注意别跟「子树深度」搞混，那个是根最深，方向正好相反。
 */
export function explodeOrder(parts, edges = []) {
  const byId = new Map(parts.map((p, i) => [p.id ?? i, p]));
  const parentOf = new Map();
  for (const e of edges) {
    if (e.from == null) continue;
    parentOf.set(e.to, e.from);
  }

  const level = new Map();
  const levelOf = (id, guard = 0) => {
    if (level.has(id)) return level.get(id);
    if (guard > 64) return 0;
    const p = parentOf.get(id);
    if (p == null || !byId.has(p)) {
      level.set(id, 0);
      return 0;
    }
    const d = levelOf(p, guard + 1) + 1;
    level.set(id, d);
    return d;
  };

  const ids = parts.map((p, i) => (p.id ?? i));
  for (const id of ids) levelOf(id);

  return ids.slice().sort((a, b) => {
    const la = level.get(a) ?? 0;
    const lb = level.get(b) ?? 0;
    if (la !== lb) return lb - la; // 离根远的先拆
    const va = byId.get(a)?.voxelCount ?? byId.get(a)?.area ?? 0;
    const vb = byId.get(b)?.voxelCount ?? byId.get(b)?.area ?? 0;
    return vb - va;
  });
}

/** 拆解时的位移方向：从整体中心指向零件中心，归一化 */
export function explodeVector(part, overallCenter) {
  const c = part.center || [0, 0, 0];
  let v = [c[0] - overallCenter[0], c[1] - overallCenter[1], c[2] - overallCenter[2]];
  const len = Math.hypot(...v);
  if (len < 1e-6) return [0, 1, 0];
  return [v[0] / len, v[1] / len, v[2] / len];
}

export function centerOf(parts) {
  if (!parts.length) return [0, 0, 0];
  const s = [0, 0, 0];
  for (const p of parts) {
    const c = p.center || [0, 0, 0];
    s[0] += c[0]; s[1] += c[1]; s[2] += c[2];
  }
  return [s[0] / parts.length, s[1] / parts.length, s[2] / parts.length];
}

// ==================== 7. 没有说明书时，从几何推装配层级 ====================

/** 两个轴对齐包围盒之间的最短间隙，重叠返回 0 */
function bboxGap3(a, b) {
  const dx = Math.max(0, a.min[0] - b.max[0], b.min[0] - a.max[0]);
  const dy = Math.max(0, a.min[1] - b.max[1], b.min[1] - a.max[1]);
  const dz = Math.max(0, a.min[2] - b.max[2], b.min[2] - a.max[2]);
  return Math.hypot(dx, dy, dz);
}

/**
 * 零件接触图：包围盒挨得够近就算接触。
 * 用来在没有装配说明书的情况下，从几何本身推出「谁撑着谁」。
 *
 * @param tolerance 间隙阈值，占整体对角线长度的比例
 */
export function contactGraph(parts, tolerance = 0.06) {
  const boxes = parts.map((p) => p.bbox).filter(Boolean);
  if (boxes.length < 2) return { edges: [], degree: parts.map(() => 0) };

  let lo = [Infinity, Infinity, Infinity];
  let hi = [-Infinity, -Infinity, -Infinity];
  for (const b of boxes) {
    for (let k = 0; k < 3; k++) {
      lo[k] = Math.min(lo[k], b.min[k]);
      hi[k] = Math.max(hi[k], b.max[k]);
    }
  }
  const diag = Math.hypot(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]);
  const limit = diag * tolerance;

  const edges = [];
  const degree = parts.map(() => 0);
  for (let i = 0; i < parts.length; i++) {
    if (!parts[i].bbox) continue;
    for (let j = i + 1; j < parts.length; j++) {
      if (!parts[j].bbox) continue;
      const g = bboxGap3(parts[i].bbox, parts[j].bbox);
      if (g <= limit) {
        edges.push({ from: i, to: j, gap: g, reason: "proximity" });
        degree[i]++;
        degree[j]++;
      }
    }
  }
  return { edges, degree };
}

/**
 * 从接触图推装配层级：体积最大的当底座，按接触图 BFS 铺开。
 * 没有接触关系的孤零件直接挂在根上。
 */
export function inferAssemblyLevels(parts, graph) {
  const n = parts.length;
  if (!n) return { levels: [], edges: [], root: null };

  let root = 0;
  for (let i = 1; i < n; i++) {
    if ((parts[i].voxelCount || 0) > (parts[root].voxelCount || 0)) root = i;
  }

  const adj = parts.map(() => []);
  for (const e of graph.edges) {
    adj[e.from].push(e.to);
    adj[e.to].push(e.from);
  }

  const level = new Array(n).fill(-1);
  level[root] = 0;
  const queue = [root];
  const edges = [];
  while (queue.length) {
    const cur = queue.shift();
    for (const nb of adj[cur]) {
      if (level[nb] >= 0) continue;
      level[nb] = level[cur] + 1;
      edges.push({ from: cur, to: nb, reason: "contact-bfs" });
      queue.push(nb);
    }
  }
  // 孤立件挂根
  for (let i = 0; i < n; i++) {
    if (level[i] < 0) {
      level[i] = 1;
      edges.push({ from: root, to: i, reason: "isolated" });
    }
  }

  return { levels: level, edges, root };
}