// 折痕阈值按零件在屏幕上的尺寸分档。每档只在跨档时重建几何。
const profiles = {
  "appliance_complex.glb": [[26, 40], [17, 30], [16, 30]],
  "mechanical_complex.glb": [[28, 61], [20, 55], [16, 49]],
  "desk_complex.glb": [[33, 82], [25, 76], [21, 70]]
};

export function profileFor(model) {
  return profiles[model] ?? profiles["desk_complex.glb"];
}

export function detailBand(pixels, previous) {
  // 距离分界线 10% 内维持原档，防止缩放和旋转时反复重建。
  if (previous === 0 && pixels < 99) return 0;
  if (previous === 2 && pixels > 396) return 2;
  if (pixels < (previous === 1 ? 81 : 90)) return 0;
  if (pixels > (previous === 1 ? 484 : 440)) return 2;
  return 1;
}

// 根据初始装配位置计算轴对齐包围盒间的最短距离。拆解后保留装配关系。
export function buildAdjacency(parts, size) {
  const tolerance = size * 0.005;
  const graph = new Map(parts.map((p) => [p.name, new Set()]));
  for (let i = 0; i < parts.length; i++) {
    const a = parts[i].geo.boundingBox;
    for (let j = i + 1; j < parts.length; j++) {
      const b = parts[j].geo.boundingBox;
      const dx = Math.max(0, a.min.x - b.max.x, b.min.x - a.max.x);
      const dy = Math.max(0, a.min.y - b.max.y, b.min.y - a.max.y);
      const dz = Math.max(0, a.min.z - b.max.z, b.min.z - a.max.z);
      if (dx * dx + dy * dy + dz * dz > tolerance * tolerance) continue;
      graph.get(parts[i].name).add(parts[j].name);
      graph.get(parts[j].name).add(parts[i].name);
    }
  }
  return graph;
}

export function neighborsOf(graph, selected) {
  const neighbors = new Set();
  for (const name of selected) {
    for (const other of graph.get(name) ?? []) {
      if (!selected.has(other)) neighbors.add(other);
    }
  }
  return neighbors;
}

export function selectionLabel(parts, selected) {
  if (!selected.size) return "none";
  const names = parts.filter((part) => selected.has(part.name)).map((p) => p.name);
  const label = names.join("+").replace(/[<>:"/\\|?*]/g, "_");
  if (label.length <= 135) return label;
  // 长文件名使用零件列表的 1 起始序号。连续选中项压成区间。
  const ranges = [];
  for (let i = 0; i < parts.length; i++) {
    if (!selected.has(parts[i].name)) continue;
    const first = i + 1;
    while (i + 1 < parts.length && selected.has(parts[i + 1].name)) i++;
    ranges.push(first === i + 1 ? String(first) : first + "-" + (i + 1));
  }
  return "parts_" + ranges.join("+");
}
