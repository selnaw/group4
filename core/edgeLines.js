import { DynamicDrawUsage } from "three";
import { LineMaterial } from "three/addons/lines/LineMaterial.js";
import { LineSegments2 } from "three/addons/lines/LineSegments2.js";
import { LineSegmentsGeometry } from "three/addons/lines/LineSegmentsGeometry.js";
import { writeSilhouettePositions } from "./edgeClassify.js";

export function createLineStyle(color) {
  return new LineMaterial({
    color,
    transparent: true,
    depthTest: true,
    depthWrite: false,
    // Give lines on the surface a small depth bias while retaining occlusion by nearer parts.
    polygonOffset: true,
    polygonOffsetFactor: 0,
    polygonOffsetUnits: -1
  });
}

export function createLine(positions, material) {
  const line = new LineSegments2(new LineSegmentsGeometry(), material);
  line.geometry.setPositions(positions);
  line.geometry.instanceCount = positions.length / 6;
  return line;
}

export function setLinePositions(line, positions) {
  line.geometry.dispose();
  line.geometry.setPositions(positions);
  line.geometry.instanceCount = positions.length / 6;
}

export function createSilhouetteLine(topology, material) {
  const line = createLine(new Float32Array(topology.shared.length * 6), material);
  line.geometry.attributes.instanceStart.data.setUsage(DynamicDrawUsage);
  line.geometry.instanceCount = 0;
  // Camera changes which edges are drawn, so the original buffer bounds cannot cull this object.
  line.frustumCulled = false;
  return line;
}

export function updateSilhouetteLine(line, topology, cameraPosition, history = null) {
  const buffer = line.geometry.attributes.instanceStart.data;
  line.geometry.instanceCount = writeSilhouettePositions(topology, cameraPosition, buffer.array, history);
  buffer.needsUpdate = true;
}
