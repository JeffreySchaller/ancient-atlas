// Run with Playwright and installed Chrome. No requests reach the shop or analytics.
const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const publicDir = path.join(__dirname, '..', 'public');
const atlas = 'https://theancientatlas.com/';
const store = 'https://editions.theancientatlas.com/';
const home = fs.readFileSync(path.join(publicDir, 'index.html'), 'utf8');
assert.doesNotMatch(home, /winter-mug|winter_mug|the-mammoth-portrait-mug|Wear the deep past/);
assert.doesNotMatch(fs.readFileSync(path.join(publicDir, 'creators/index.html'), 'utf8'),
  /<a[^>]*href="https:\/\/editions\.theancientatlas\.com[^>]*target="_blank"/);
const bundle = fs.readFileSync(path.join(publicDir,'experiences/feel-the-weight/index.html'), 'utf8');
const template = JSON.parse(bundle.match(/<script type="__bundler\/template">([\s\S]+?)<\/script>/)[1]);
assert.doesNotMatch(template, /href="{{ editionsHref }}" target="_blank"|the Mammoth and the Sabertooth/);
assert.match(template, /editionsBase \+ '\?from=feel-the-weight'/);

(async () => {
  const browser = await chromium.launch({ channel: 'chrome' });
  try {
    for (const mobile of [false, true]) {
      const page = await browser.newPage({ viewport: { width: mobile ? 390 : 1440, height: 850 } });
      page.setDefaultTimeout(30000);
      let downloads = 0;
      await page.addInitScript(() => {
        localStorage.setItem('aa_welcomeSeen_v1', '1');
        localStorage.setItem('atlas-analytics-v1', 'granted');
      });
      await page.route('**/*', async route => {
        const url = new URL(route.request().url());
        if (url.href.startsWith(store)) return route.fulfill({ body: 'Product fixture', contentType: 'text/html' });
        if (!url.href.startsWith(atlas)) {
          if (['unpkg.com', 'cdn.jsdelivr.net'].includes(url.hostname)) return route.continue();
          return route.abort();
        }
        const file = path.join(publicDir, url.pathname === '/' ? 'index.html' : url.pathname);
        if (!fs.existsSync(file) || !fs.statSync(file).isFile()) return route.abort();
        if (url.pathname.endsWith('/alignment.mp4')) downloads++;
        return route.fulfill({ path: file });
      });
      const events = () => page.evaluate(() => Array.from(window.dataLayer, args => [...args])
        .filter(([type, name]) => type === 'event' && name.endsWith('_promotion'))
        .map(([, name, data]) => [name, data.promotion_id, data.creative_slot]));
      const wait = ms => page.waitForTimeout(ms);
      await page.goto(atlas, { waitUntil:'domcontentloaded' });
      const card = page.locator(mobile ? '.mf-ed-strip' : '.ed-bloom');
      const tile = page.locator('.ed-tile');
      const video = card.locator('video');
      const motion = card.locator('button');
      const slot = mobile ? 'atlas_mobile' : 'atlas_desktop';
      const offer = card.locator('.ed-product');
      const all = card.locator('.ed-all');
      assert.equal((await tile.getAttribute('href')), store);
      assert.equal(new URL(await all.getAttribute('href')).pathname, '/');
      assert.equal(await page.locator('a[href^="' + store + '"][target="_blank"]').count(), 0);
      const url = new URL(await offer.getAttribute('href'));
      assert.equal(url.href.split('?')[0], store + 'products/alignment-mug');
      assert.deepEqual(Object.fromEntries(url.searchParams), {
        utm_source: 'atlas', utm_medium: 'referral', utm_campaign: 'alignment_mug', utm_content: slot
      });
      await wait(1100);
      assert.equal(downloads, 0);
      assert.deepEqual(await events(), []);
      if (mobile) {
        await card.scrollIntoViewIfNeeded();
      } else {
        assert.equal(await card.isVisible(), false);
        await tile.focus();
        await page.keyboard.press('Tab');
        assert(await offer.evaluate(a => a === document.activeElement));
        await page.keyboard.press('Escape');
        assert.equal(await card.isVisible(), false);
        assert(await tile.evaluate(a => a === document.activeElement));
        await page.keyboard.press('ArrowDown');
        assert(await offer.evaluate(a => a === document.activeElement));
        await page.keyboard.press('Escape');
        await tile.evaluate(a => a.blur());
        await tile.hover();
        await offer.hover();
      }
      await motion.waitFor({state:'visible'});
      await wait(1100);
      assert(downloads > 0);
      assert(await video.evaluate(v => !v.paused && v.currentTime > 0));
      const view = ['view_promotion', 'alignment_mug', slot];
      assert.deepEqual(await events(), [view]);
      await motion.click();
      assert(await video.evaluate(v => v.paused));
      await motion.click();
      assert(await video.evaluate(v => !v.paused));
      await page.emulateMedia({reducedMotion:'reduce'});
      await motion.waitFor({state:'hidden'});
      assert(await video.evaluate(v => v.paused));
      await offer.evaluate(a => a.addEventListener('click', e => e.preventDefault(), {once:true}));
      await offer.click();
      assert.deepEqual(await events(), [view, ['select_promotion', 'alignment_mug', slot]]);
      await offer.click();
      await page.waitForURL(url.href);
      assert.equal(page.context().pages().length, 1);
      downloads = 0;
      await page.goBack({waitUntil:'domcontentloaded'});
      assert.equal(page.url(), atlas);
      if (mobile) await card.scrollIntoViewIfNeeded();
      else await tile.focus();
      await wait(400);
      assert.equal(downloads, 0);
      await all.click();
      await page.waitForURL(store + '**');
      assert.equal(new URL(page.url()).pathname, '/');
      await page.goBack({waitUntil:'domcontentloaded'});
      assert.equal(page.url(), atlas);
      await page.close();
      console.log(slot + ' passed. Lazy motion, reduced motion, consented tracking, same-tab navigation and Back.');
    }
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
