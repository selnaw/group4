// For explicitly selected closed line drawings. Silhouettes with real holes use
// the original solid-mask path instead. Four-neighbour flood fill separates
// enclosed paper regions from the paper connected to the image border.
export function fillClosedDrawing(strokes, w, h) {
  if (w < 3 || h < 3 || strokes.length !== w * h) throw new Error("图像尺寸无效");
  const total = w * h;
  const labels = new Int32Array(total).fill(-1);
  const queue = new Int32Array(total);
  let head = 0, tail = 0;
  const neighbors = (p, visit) => {
    const x = p % w;
    if (x) visit(p - 1);
    if (x + 1 < w) visit(p + 1);
    if (p >= w) visit(p - w);
    if (p + w < total) visit(p + w);
  };
  const exterior = p => {
    if (!strokes[p] && labels[p] === -1) {
      labels[p] = -2;
      queue[tail++] = p;
    }
  };
  for (let x = 0; x < w; x++) { exterior(x); exterior((h - 1) * w + x); }
  for (let y = 0; y < h; y++) { exterior(y * w); exterior(y * w + w - 1); }
  while (head < tail) neighbors(queue[head++], exterior);

  let regions = 0;
  for (let p = 0; p < total; p++) {
    if (strokes[p] || labels[p] !== -1) continue;
    head = 0; tail = 1; queue[0] = p; labels[p] = regions;
    const visit = q => {
      if (!strokes[q] && labels[q] === -1) {
        labels[q] = regions;
        queue[tail++] = q;
      }
    };
    while (head < tail) neighbors(queue[head++], visit);
    regions++;
  }
  if (!regions) throw new Error("没有找到封闭区域，请闭合轮廓、留出四周白边，或改用色块 / 剪影模式");

  // Assign outline pixels to their nearest enclosed region so the original
  // strokes do not become a separate, hollow component around the solid body.
  head = 0; tail = 0;
  for (let p = 0; p < total; p++) if (labels[p] >= 0) queue[tail++] = p;
  while (head < tail) {
    const p = queue[head++];
    neighbors(p, q => {
      if (strokes[q] && labels[q] === -1) {
        labels[q] = labels[p];
        queue[tail++] = q;
      }
    });
  }
  const mask = new Uint8Array(total);
  let added = 0;
  for (let p = 0; p < total; p++) {
    if (labels[p] >= 0) { mask[p] = 1; if (!strokes[p]) added++; }
  }
  return { mask, labels, regions, added };
}
