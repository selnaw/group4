// Run with Node 18+: node tools/test_drawing_mask.mjs
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import test from 'node:test';
const source = await readFile(new URL('../core/drawingMask.js', import.meta.url), 'utf8');
const { fillClosedDrawing } = await import('data:text/javascript;base64,' + Buffer.from(source).toString('base64'));
const w = 40, h = 40;
function rect(a, x0, y0, x1, y1) {
  for (let x = x0; x <= x1; x++) a[y0 * w + x] = a[y1 * w + x] = 1;
  for (let y = y0; y <= y1; y++) a[y * w + x0] = a[y * w + x1] = 1;
}
test('closed box fills its interior and leaves the exterior empty', () => {
  const a = new Uint8Array(w * h); rect(a, 5, 5, 34, 34);
  const result = fillClosedDrawing(a, w, h);
  assert.equal(result.mask.reduce((s, v) => s + v, 0), 900);
  assert.equal(result.regions, 1);
  assert.equal(result.mask[20 * w + 20], 1);
  assert.equal(result.mask[0], 0);
  assert.equal(a[20 * w + 20], 0, 'input is unchanged');
});
test('disconnected closed parts retain separate labels', () => {
  const a = new Uint8Array(w * h); rect(a, 3, 5, 15, 30); rect(a, 24, 5, 36, 30);
  const result = fillClosedDrawing(a, w, h);
  assert.equal(result.regions, 2);
  assert.notEqual(result.labels[10 * w + 10], result.labels[10 * w + 30]);
  assert.equal(result.mask[10 * w + 20], 0);
});
test('internal dividing line separates labels without making a cavity', () => {
  const a = new Uint8Array(w * h); rect(a, 5, 5, 34, 34);
  for (let y = 5; y <= 34; y++) a[y * w + 20] = 1;
  const result = fillClosedDrawing(a, w, h);
  assert.equal(result.regions, 2);
  assert.equal(result.mask.reduce((s, v) => s + v, 0), 900);
});
test('open contours and blank images give actionable errors', () => {
  const a = new Uint8Array(w * h); rect(a, 5, 5, 34, 34); a[5 * w + 20] = 0;
  assert.throws(() => fillClosedDrawing(a, w, h), /封闭区域/);
  assert.throws(() => fillClosedDrawing(new Uint8Array(w * h), w, h), /封闭区域/);
});
