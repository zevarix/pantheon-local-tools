// Optional real-browser qualification of an actual Zensical 0.1.6 /docs/ build.
// DOCS_SITE=/absolute/site PLAYWRIGHT_MODULE=/path/to/playwright/index.mjs node scripts/check-zensical-mode.mjs
import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { readFile, stat, realpath } from 'node:fs/promises';
import { resolve, extname, relative, isAbsolute, sep } from 'node:path';
import { pathToFileURL } from 'node:url';

if (!process.env.DOCS_SITE) throw new Error('Set DOCS_SITE to a built Zensical site directory.');
const root = await realpath(resolve(process.env.DOCS_SITE));
const playwright = await import(process.env.PLAYWRIGHT_MODULE
  ? pathToFileURL(resolve(process.env.PLAYWRIGHT_MODULE)).href : 'playwright');
const types = { '.html': 'text/html;charset=utf-8', '.js': 'application/javascript',
  '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml',
  '.woff2': 'font/woff2', '.xml': 'application/xml', '.wasm': 'application/wasm' };
const server = createServer(async (request, response) => {
  try {
    const pathname = new URL(request.url, 'http://127.0.0.1').pathname;
    if (!pathname.startsWith('/docs/')) throw new Error('Outside docs mount');
    let target = resolve(root, '.' + decodeURIComponent(pathname.slice(5)));
    if ((await stat(target)).isDirectory()) target = resolve(target, 'index.html');
    target = await realpath(target);
    const part = relative(root, target);
    if (isAbsolute(part) || part === '..' || part.startsWith('..' + sep)) throw new Error('Outside site');
    const data = await readFile(target);
    response.writeHead(200, { 'Content-Type': types[extname(target)] || 'application/octet-stream' });
    response.end(data);
  } catch {
    response.writeHead(404);
    response.end();
  }
});
await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
const base = 'http://127.0.0.1:' + server.address().port;
const engines = process.env.TEST_BROWSER ? [process.env.TEST_BROWSER] : ['chromium', 'firefox', 'webkit'];
try {
  for (const engine of engines) {
    const browser = await playwright[engine].launch({ headless: true });
    try {
      for (const width of [1440, 390, 320]) {
        for (const initial of ['light', 'dark']) {
          const context = await browser.newContext({ viewport: { width, height: 900 },
            colorScheme: initial, reducedMotion: 'reduce' });
          const errors = [], external = [];
          await context.route('**/*', route => {
            if (route.request().url().startsWith(base + '/')) return route.continue();
            external.push(route.request().url());
            return route.abort();
          });
          try {
            const page = await context.newPage();
            page.on('pageerror', error => errors.push(error.message));
            await page.goto(base + '/docs/');
            const group = page.getByRole('group', { name: 'Appearance', exact: true });
            await group.waitFor({ state: 'visible' });
            const light = group.getByRole('button', { name: 'Light', exact: true });
            const dark = group.getByRole('button', { name: 'Dark', exact: true });
            const verify = async mode => {
              const scheme = mode === 'dark' ? 'slate' : 'default';
              await page.waitForFunction(s => document.body.dataset.mdColorScheme === s, scheme);
              assert.equal(await light.getAttribute('aria-pressed'), String(mode === 'light'));
              assert.equal(await dark.getAttribute('aria-pressed'), String(mode === 'dark'));
              assert.equal(await group.count(), 1);
              assert.equal(await page.locator('form[data-md-component="palette"]').isVisible(), false);
              const bounds = await group.boundingBox();
              assert.ok(bounds && bounds.x >= 0 && bounds.x + bounds.width <= width + 1, 'selector fits');
              assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), 'page fits');
            };
            await verify(initial);
            const selected = initial === 'light' ? 'dark' : 'light';
            const button = selected === 'dark' ? dark : light;
            await button.focus();
            await page.keyboard.press('Enter');
            await verify(selected);
            // An OS change does not overwrite an explicit reading preference.
            await page.emulateMedia({ colorScheme: selected });
            await verify(selected);
            await page.emulateMedia({ colorScheme: initial });
            await verify(selected);
            await page.reload();
            await group.waitFor({ state: 'visible' });
            await verify(selected);
            await page.locator('article a[href*="doctor"]:visible').first().click();
            await page.waitForURL(base + '/docs/doctor/');
            await group.waitFor({ state: 'visible' });
            await verify(selected);
            await (initial === 'light' ? light : dark).click();
            await verify(initial);
            assert.deepEqual(errors, []);
            assert.deepEqual(external, []);
            console.log('PASS', engine, width, initial, 'system initial, native state, keyboard, persistence, navigation and layout');
          } finally { await context.close(); }
        }
      }
      const fallback = await browser.newContext({ colorScheme: 'dark' });
      try {
        await fallback.route('**/zensical-mode-control.js', route => route.abort());
        const page = await fallback.newPage();
        await page.goto(base + '/docs/');
        await page.waitForFunction(() => document.body.dataset.mdColorScheme === 'slate');
        const form = page.locator('form[data-md-component="palette"]');
        assert.equal(await form.isVisible(), true);
        assert.equal(await page.locator('.zt-zensical-mode').count(), 0);
        await form.locator('label[for="__palette_0"]:visible').click();
        await page.waitForFunction(() => document.body.dataset.mdColorScheme === 'default');
        console.log('PASS', engine, 'native control fallback when bridge unavailable');
      } finally { await fallback.close(); }
    } finally { await browser.close(); }
  }
} finally { server.close(); }
