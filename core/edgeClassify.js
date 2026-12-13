import { MathUtils, Triangle, Vector3 } from "three";

export const EDGE_TYPES = { crease: 0, boundary: 1, silhouette: 2 };
const GRAZING_SINE = Math.sin(MathUtils.degToRad(0.05));

// GLB and OBJ can split vertices at normal or UV seams. Match by position within each part.
export function buildEdgeTopology(geometry) {
  const positions = geometry.getAttribute("position");
  const index = geometry.getIndex();
  geometry.computeBoundingBox();
  const size = geometry.boundingBox.getSize(new Vector3());
  const origin = geometry.boundingBox.min;
  const tolerance = Math.max(size.x, size.y, size.z) * 1e-6 || 1;
  const vertices = Array.from({ length: positions.count }, (_, i) => new Vector3().fromBufferAttribute(positions, i));
  const keys = vertices.map(({ x, y, z }) =>
    [x - origin.x, y - origin.y, z - origin.z].map((value) => Math.round(value / tolerance)).join(",")
  );
  const edges = new Map();
  const faces = [];
  const triangle = new Triangle();
  const normal = new Vector3();
  const triangleIndices = [0, 0, 0];
  const vertexCount = index ? index.count : positions.count;

  for (let i = 0; i + 2 < vertexCount; i += 3) {
    for (let corner = 0; corner < 3; corner++) {
      triangleIndices[corner] = index ? index.getX(i + corner) : i + corner;
    }
    const [a, b, c] = triangleIndices;
    if (keys[a] === keys[b] || keys[a] === keys[c] || keys[b] === keys[c]) continue;
    triangle.set(vertices[a], vertices[b], vertices[c]).getNormal(normal);
    if (normal.lengthSq() === 0) continue;
    const faceNormal = normal.clone();
    const faceIndex = faces.length;
    faces.push({ normal: faceNormal, point: vertices[a] });

    for (let corner = 0; corner < 3; corner++) {
      const from = triangleIndices[corner];
      const to = triangleIndices[(corner + 1) % 3];
      const key = keys[from] < keys[to] ? keys[from] + "|" + keys[to] : keys[to] + "|" + keys[from];
      let edge = edges.get(key);
      if (!edge) {
        edge = { from: vertices[from], to: vertices[to], faces: [], minDot: 1 };
        edges.set(key, edge);
      }
      for (const adjacent of edge.faces) {
        edge.minDot = Math.min(edge.minDot, faceNormal.dot(faces[adjacent].normal));
      }
      edge.faces.push(faceIndex);
    }
  }

  const shared = [];
  const boundary = [];
  for (const edge of edges.values()) {
    if (edge.faces.length === 1) {
      boundary.push(...edge.from.toArray(), ...edge.to.toArray());
    } else {
      shared.push(edge);
    }
  }
  return { shared, faces, bounds: geometry.boundingBox.clone(), boundary: new Float32Array(boundary) };
}

export function getCreasePositions(topology, angleDeg) {
  const positions = [];
  const threshold = Math.cos(MathUtils.degToRad(angleDeg));
  for (const edge of topology.shared) {
    if (edge.minDot <= threshold + 1e-10) {
      positions.push(...edge.from.toArray(), ...edge.to.toArray());
    }
  }
  return new Float32Array(positions);
}

export function writeSilhouettePositions(topology, cameraPosition, positions, history = null) {
  const { faces, bounds } = topology;
  const signs = history ?? new Int8Array(faces.length);
  // 用到包围盒的最近距离限制迟滞范围。共面三角形共用尺度，近景自动收窄。
  const margin = history ? bounds.distanceToPoint(cameraPosition) * GRAZING_SINE : 0;
  const toCamera = new Vector3();
  for (let i = 0; i < faces.length; i++) {
    const { normal, point } = faces[i];
    const distance = normal.dot(toCamera.subVectors(cameraPosition, point));
    // 每个面只判定一次，防止它的三条边在临界角各自翻转。首帧按真实朝向初始化。
    if (signs[i] && Math.abs(distance) < margin) continue;
    signs[i] = distance >= 0 ? 1 : -1;
  }
  let offset = 0;
  for (const edge of topology.shared) {
    const first = signs[edge.faces[0]];
    if (edge.faces.some((index) => signs[index] !== first)) {
      edge.from.toArray(positions, offset);
      edge.to.toArray(positions, offset + 3);
      offset += 6;
    }
  }
  return offset / 6;
}

// The two-argument form gives view-independent edges. A perspective eye adds silhouette segments.
export function classifyEdges(geometry, angleDeg, cameraPosition = null) {
  const topology = buildEdgeTopology(geometry);
  const creases = getCreasePositions(topology, angleDeg);
  const silhouettes = new Float32Array(cameraPosition ? topology.shared.length * 6 : 0);
  const silhouetteCount = cameraPosition ? writeSilhouettePositions(topology, cameraPosition, silhouettes) : 0;
  const positions = new Float32Array(creases.length + topology.boundary.length + silhouetteCount * 6);
  positions.set(creases);
  positions.set(topology.boundary, creases.length);
  positions.set(silhouettes.subarray(0, silhouetteCount * 6), creases.length + topology.boundary.length);

  const types = new Uint8Array(positions.length / 6);
  const creaseCount = creases.length / 6;
  const boundaryEnd = creaseCount + topology.boundary.length / 6;
  types.fill(EDGE_TYPES.crease, 0, creaseCount);
  types.fill(EDGE_TYPES.boundary, creaseCount, boundaryEnd);
  types.fill(EDGE_TYPES.silhouette, boundaryEnd);
  return { positions, types };
}
