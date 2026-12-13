// 仅在实验脚本请求测量时加载。使用与出图相同的几何、线宽、相机和深度偏移。
import * as THREE from "three";
import { createLine, createLineStyle } from "../core/edgeLines.js";

// 两个端点相同的折痕和外轮廓共享编号。0 为背景，65535 表示可见目标表面。
function indexedLine(source, ids, style) {
  const count = source.geometry.instanceCount;
  const positions = source.geometry.attributes.instanceStart.data.array.subarray(0, 6 * count);
  const colors = new Float32Array(count * 6);
  for (let i = 0; i < positions.length; i += 6) {
    const a = positions.subarray(i, i + 3).join(",");
    const b = positions.subarray(i + 3, i + 6).join(",");
    const key = a < b ? a + "/" + b : b + "/" + a;
    if (!ids.has(key)) ids.set(key, ids.size + 1);
    const id = ids.get(key);
    if (id >= 65535) throw new Error("目标边段数超过编码范围");
    const color = [Math.floor(id / 256) / 255, (id % 256) / 255, 0];
    colors.set(color, i);
    colors.set(color, i + 3);
  }
  const line = createLine(positions, style);
  line.geometry.setColors(colors);
  return line;
}

function capturePane(renderer, camera, parts, target, width, height) {
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0);
  const buffer = new THREE.WebGLRenderTarget(width, height);
  const previous = renderer.getRenderTarget();
  const black = new THREE.MeshBasicMaterial({ color: 0, side: THREE.DoubleSide });
  const yellow = new THREE.MeshBasicMaterial({ color: 0xffff00, side: THREE.DoubleSide });
  const resources = [black, yellow, buffer];
  const styles = new Map();
  const ids = new Map();
  const pixels = new Uint8Array(width * height * 4);
  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  const ctx = canvas.getContext("2d");
  const image = ctx.createImageData(width, height);

  function styleFor(mat, indexed) {
    const key = [mat.linewidth, mat.opacity, indexed].join("/");
    if (!styles.has(key)) {
      const style = createLineStyle(0xffffff);
      style.linewidth = mat.linewidth;
      style.resolution.set(width, height);
      style.vertexColors = indexed;
      style.opacity = indexed ? 1 : mat.opacity;
      styles.set(key, style);
      resources.push(style);
    }
    return styles.get(key);
  }

  try {
    // 实验采用原装配姿态。每次都绘制所有实体，遮挡目标的零件同样写入深度。
    renderer.setRenderTarget(buffer);
    for (const indexed of [true, false]) {
      scene.clear();
      for (const part of parts) {
        const selected = part.name === target;
        scene.add(new THREE.Mesh(part.geo, indexed && selected ? yellow : black));
        if (indexed && !selected) continue;
        for (const line of [part.lowLine, part.highLine, part.boundary, part.silhouette]) {
          if (!line.visible || !line.geometry.instanceCount || !line.material.opacity) continue;
          const style = styleFor(line.material, indexed);
          if (indexed) {
            const obj = indexedLine(line, ids, style);
            // 交叉处优先标记外轮廓，使轮廓模式和统一模式可比。
            obj.renderOrder = line === part.silhouette ? 2 : 1;
            scene.add(obj);
            resources.push(obj.geometry);
          } else {
            const obj = line.clone(false);
            obj.material = style;
            scene.add(obj);
          }
        }
      }
      renderer.render(scene, camera);
      renderer.readRenderTargetPixels(buffer, 0, 0, width, height, pixels);
      // R/G 保存目标 ID，B 保存白线叠加在黑底上的不透明度。WebGL 原点在左下。
      for (let y = 0; y < height; y++) {
        let dst = (height - 1 - y) * width * 4;
        for (let src = y * width * 4; src < (y + 1) * width * 4; src += 4, dst += 4) {
          if (indexed) {
            image.data[dst] = pixels[src];
            image.data[dst + 1] = pixels[src + 1];
            image.data[dst + 3] = 255;
          } else {
            image.data[dst + 2] = pixels[src];
          }
        }
      }
    }
    ctx.putImageData(image, 0, 0);
    return canvas.toDataURL("image/png");
  } finally {
    renderer.setRenderTarget(previous);
    resources.forEach((r) => r.dispose());
  }
}

export function captureEvidence(renderer, camera, parts, target, mode, applyMode, width, extraReference) {
  const panes = mode === "compare" ? [["left", "uniform"], ["right", "emphasis"]] : [["full", mode]];
  if (extraReference) panes.push(["reference", "uniform"]);
  return panes.map(([side, actualMode]) => {
    applyMode(actualMode);
    const data = capturePane(renderer, camera, parts, target, width, renderer.domElement.height);
    return { side, data };
  });
}
