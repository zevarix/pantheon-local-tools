// Regression for #188. Keep the first Back immediate, before search settles.
import assert from 'node:assert/strict';
import { realpath, stat } from 'node:fs/promises';
import { resolve, sep } from 'node:path';
import { pathToFileURL } from 'node:url';

if (!process.env.DOCS_SITE) throw new Error('Set DOCS_SITE to a built site directory.');
const root = await realpath(process.env.DOCS_SITE);
const playwright = await import(process.env.PLAYWRIGHT_MODULE
  ? pathToFileURL(resolve(process.env.PLAYWRIGHT_MODULE)).href : 'playwright');
const base = 'https://plt.test/docs/';
const engines = process.env.TEST_BROWSER ? [process.env.TEST_BROWSER] : ['chromium', 'firefox', 'webkit'];

for (const engine of engines) {
  const browser = await playwright[engine].launch();
  try {
    for (const colorScheme of ['light', 'dark']) {
      const context = await browser.newContext({ colorScheme, reducedMotion: 'reduce' });
      try {
        const errors = [];
        await context.route('**/*', async route => {
          const url = route.request().url();
          if (!url.startsWith(base)) {
            errors.push('Unexpected request ' + url);
            return route.abort();
          }
          const path = decodeURIComponent(new URL(url).pathname.slice('/docs/'.length));
          const file = !path || path.endsWith('/') ? path + 'index.html' : path;
          const target = await realpath(resolve(root, file));
          assert.ok(target.startsWith(root + sep) && (await stat(target)).isFile());
          await route.fulfill({ path: target });
        });
        const page = await context.newPage();
        page.on('pageerror', error => errors.push(error.message));
        // Observe the actual loader. The timing-dependent exception alone is
        // unreliable as a regression signal on fast or cached navigations.
        await page.addInitScript(() => {
          const open = XMLHttpRequest.prototype.open;
          XMLHttpRequest.prototype.open = function (method, url, ...args) {
            if (new URL(url, location.href).pathname === '/docs/search.json') {
              this.addEventListener('load', () => { window.searchResponseType = this.responseType; });
            }
            return open.call(this, method, url, ...args);
          };
        });
        await page.goto(base);
        await page.locator('article a[href="doctor/"]').first().click();
        await page.waitForURL(base + 'doctor/');
        await page.goBack();
        await page.waitForURL(base);
        await page.goForward();
        await page.waitForURL(base + 'doctor/');
        await page.goto(base);
        await page.locator('.md-search__button').click();
        await page.getByRole('combobox', { name: 'Search' }).fill('Doctor diagnostics');
        const result = page.locator('a[role="option"][href$="/doctor/"]').first();
        await result.waitFor();
        assert.equal(await page.evaluate(() => window.searchResponseType), 'text');
        await result.click();
        await page.waitForURL(base + 'doctor/');
        await page.getByRole('heading', { level: 1, name: 'Doctor diagnostics' }).waitFor();
        await page.waitForFunction(s => document.body.dataset.mdColorScheme === s,
          colorScheme === 'dark' ? 'slate' : 'default');
        assert.deepEqual(errors, []);
        console.log('PASS', engine, colorScheme, 'immediate Back, Forward, revisit and search');
      } finally { await context.close(); }
    }
  } finally { await browser.close(); }
}
