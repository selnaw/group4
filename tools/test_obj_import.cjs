// npm install playwright; VIEWER_BROWSER=msedge node tools/test_obj_import.cjs
// Uses only temporary in-memory uploads; does not overwrite archived evidence.
const { chromium } = require('playwright');
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const root = path.resolve(__dirname, '..');

(async () => {
  const browser = await chromium.launch({ channel: process.env.VIEWER_BROWSER || 'chrome', headless: true });
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  await page.route('**/*', async route => {
    const url = new URL(route.request().url());
    if (url.hostname !== '127.0.0.1') return route.abort();
    const file = path.resolve(root, '.' + decodeURIComponent(url.pathname));
    if (!file.startsWith(root + path.sep) || !fs.existsSync(file)) return route.fulfill({ status: 404 });
    const contentType = { '.js': 'text/javascript', '.html': 'text/html', '.glb': 'model/gltf-binary' }[path.extname(file)] || 'text/plain';
    return route.fulfill({ path: file, contentType });
  });
  async function upload(text, parts, faces) {
    await page.setInputFiles('#objFile', { name: 'regression.obj', mimeType: 'text/plain', buffer: Buffer.from(text) });
    await page.waitForFunction(({ parts, faces }) =>
      document.querySelector('#statParts').textContent === String(parts) &&
      document.querySelector('#statFaces').textContent.replaceAll(',', '') === String(faces), { parts, faces });
    assert.equal(await page.locator('#partList button[aria-pressed="true"]').count(), 1);
  }
  function isolatedTriangles(count, names) {
    let text = '';
    for (let i = 0; i < count; i++) {
      if (names) text += `o ${names[i]}\n`;
      text += `v ${i * 3} 0 0\nv ${i * 3 + 1} 0 0\nv ${i * 3} 1 0\nf ${i * 3 + 1} ${i * 3 + 2} ${i * 3 + 3}\n`;
    }
    return text;
  }
  try {
    await page.goto('http://127.0.0.1/cartoon_line_viewer.html');
    await page.waitForFunction(() => document.querySelector('#statParts').textContent === '20');
    const stool = fs.readFileSync(path.join(root, 'test_furniture/stool_merged.obj'), 'utf8');
    const n = stool.split(/\r?\n/).filter(line => /^v /.test(line)).length;
    const panel = `\nv 1000 0 0\nv 1100 0 0\nv 1100 100 0\nv 1000 100 0\nf ${n + 1} ${n + 2} ${n + 3}\nf ${n + 1} ${n + 3} ${n + 4}\n`;
    await upload(stool + panel, 7, 110);
    console.log('PASS: independent two-triangle panel retained (7 parts, 110 triangles)');
    await upload(isolatedTriangles(3), 3, 3);
    console.log('PASS: one-triangle components retained');
    await upload(isolatedTriangles(121), 120, 121);
    console.log('PASS: 120-part cap merges tail without losing any of 121 triangles');

    await upload(isolatedTriangles(4, ['Same', 'Same', 'Same_2', 'Same']), 4, 4);
    const buttons = page.locator('#partList button');
    const names = await buttons.allTextContents();
    assert.equal(new Set(names).size, 4, 'names remain unique even when suffixes collide');
    for (let i = 0; i < 4; i++) {
      await buttons.nth(i).click();
      assert.equal(await page.locator('#partList button[aria-pressed="true"]').count(), 1);
      assert.equal(await buttons.nth(i).getAttribute('aria-pressed'), 'true');
      assert.match(await page.locator('#selectionSummary').innerText(), /已选 1 \/ 4/);
    }
    await buttons.nth(0).click({ modifiers: ['Control'] });
    assert.equal(await page.locator('#partList button[aria-pressed="true"]').count(), 2);
    assert.match(await page.locator('#selectionSummary').innerText(), /已选 2 \/ 4/);
    await buttons.nth(0).click({ modifiers: ['Control'] });
    assert.equal(await page.locator('#partList button[aria-pressed="true"]').count(), 1);
    console.log('PASS: duplicate names, suffix collisions, single-select and Ctrl multi-select');
    for (const [name, parts, faces] of [['stool_truth', 9, 108], ['stool_merged', 6, 108], ['desk_truth', 10, 120], ['wardrobe_truth', 14, 168]]) {
      await upload(fs.readFileSync(path.join(root, 'test_furniture', name + '.obj'), 'utf8'), parts, faces);
    }
    assert.deepEqual(errors, []);
    console.log('PASS: all four existing OBJ samples unchanged; no page errors');
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
