import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
const source = fs.readFileSync(new URL('../public/assets/js/analytics.js', import.meta.url), 'utf8');
function setup({ hostname = 'theancientatlas.com', choice, gpc = false } = {}) {
 const scripts = [], storage = new Map(choice ? [['atlas-analytics-v1', choice]] : []), navigation = [];
 const button = choice => ({ dataset: { choice }, focus() {}, addEventListener(_, fn) { this.click = fn; } });
 const allow = button('granted'), deny = button('denied'), paragraph = {};
 const panel = { setAttribute() {}, querySelector(s) { return s === 'p' ? paragraph : s.includes('denied') ? deny : allow; }, querySelectorAll() { return [allow, deny]; } };
 const settings = button();
 const events = [];
 const document = {
   referrer: 'https://example.com/private?email=secret',
   createElement(tag) { return tag === 'section' ? panel : tag === 'button' ? settings : {}; },
   head: { appendChild(el) { if (el.src) scripts.push(el); } },
   body: { appendChild() {} },
   getElementById() { return null; },
   querySelector() { return null; },
   dispatchEvent(event) { events.push(event.type); }
 };
 const location = { hostname, origin: 'https://' + hostname, pathname: '/', search: '?utm_source=google&email=private%40example.com&site=private', reload() { navigation.push('reload'); } };
 const window = {};
 vm.runInNewContext(source, { window, document, location, navigator: { globalPrivacyControl: gpc }, localStorage: { getItem: k => storage.get(k) || null, setItem: (k,v) => storage.set(k,v) }, URL, URLSearchParams, Event });
 return { scripts, panel, allow, deny, window, navigation, events, commands: () => Array.from(window.dataLayer || [], args => Array.from(args)) };
}
const fresh = setup();
assert.equal(fresh.scripts.length, 0);
assert.equal(fresh.panel.hidden, false);
assert.match(fresh.panel.innerHTML, /views and clicks on Editions offers/);
fresh.window.atlasAnalytics('atlas_site_view', 'Giza');
assert.equal(fresh.window.atlasAnalytics('view_promotion', 'atlas_desktop'), undefined);
assert.equal(fresh.commands().length, 0);
fresh.deny.click();
assert.equal(fresh.window.atlasAnalytics('select_promotion', 'atlas_mobile'), undefined);
assert.deepEqual(fresh.events, ['atlas-analytics-ready']);
assert.equal(fresh.commands().length, 0);
assert.equal(fresh.scripts.length, 0);
const accepted = setup();
accepted.allow.click();
accepted.allow.click();
assert.equal(accepted.scripts.length, 1);
assert.deepEqual(accepted.events, ['atlas-analytics-ready', 'atlas-analytics-started']);
const config = accepted.commands().find(c => c[0] === 'config');
assert.equal(config[1], 'G-LZSJ94PNP6');
assert.equal(config[2].allow_google_signals, false);
assert.equal(config[2].allow_ad_personalization_signals, false);
assert.equal(config[2].page_referrer, 'https://example.com/');
assert(!config[2].page_location.includes('private'));
const consent = accepted.commands().filter(c => c[0] === 'consent');
assert.equal(consent[0][2].ad_storage, 'denied');
assert.equal(consent[1][2].analytics_storage, 'granted');
accepted.window.atlasAnalytics('atlas_site_view', 'Giza');
accepted.window.atlasAnalytics('atlas_video_open', 'b7hG-LASJIU');
assert.equal(accepted.commands().filter(c => c[0] === 'event').length, 2);
accepted.window.atlasAnalytics('atlas_video_open', 'not-a-video-id');
accepted.window.atlasAnalytics('unknown', 'secret');
assert.equal(accepted.commands().filter(c => c[0] === 'event').length, 2);
for (const event of ['view_promotion', 'select_promotion']) {
  for (const slot of ['atlas_desktop', 'atlas_mobile']) {
    assert.equal(accepted.window.atlasAnalytics(event, slot), true);
    const promotion = { promotion_id: 'winter_mug', promotion_name: 'Mammoth Portrait Mug', creative_slot: slot };
    assert.deepEqual(structuredClone(accepted.commands().at(-1)), ['event', event, {
      send_to: 'G-LZSJ94PNP6',
      ...promotion,
      items: [{ item_id: 'the-mammoth-portrait-mug', item_name: 'Mammoth Portrait Mug', ...promotion }]
    }]);
  }
  for (const invalid of ['other', 'atlas_mobile ', null, ['atlas_desktop']]) {
    assert.equal(accepted.window.atlasAnalytics(event, invalid), undefined);
  }
}
assert.equal(accepted.window.atlasAnalytics('purchase', 'atlas_desktop'), undefined);
assert.equal(accepted.commands().filter(c => c[0] === 'event').length, 6);
accepted.deny.click();
assert.equal(accepted.commands().at(-1)[2].analytics_storage, 'denied');
assert.equal(accepted.navigation[0], 'reload');
accepted.window.atlasAnalytics('atlas_site_view', 'Giza');
assert.equal(accepted.window.atlasAnalytics('select_promotion', 'atlas_desktop'), undefined);
assert.equal(accepted.commands().filter(c => c[0] === 'event').length, 6);
const gpc = setup({ choice: 'granted', gpc: true });
assert.equal(gpc.scripts.length, 0);
gpc.allow.click();
assert.equal(gpc.scripts.length, 0);
assert.equal(gpc.window.atlasAnalytics('view_promotion', 'atlas_mobile'), undefined);
assert.equal(gpc.commands().length, 0);
assert.deepEqual(gpc.events, ['atlas-analytics-ready']);
const remembered = setup({ hostname: 'www.theancientatlas.com', choice: 'granted' });
assert.equal(remembered.scripts.length, 1);
assert.deepEqual(remembered.events, ['atlas-analytics-ready', 'atlas-analytics-started']);
for (const hostname of ['localhost', 'preview.netlify.app', 'editions.theancientatlas.com']) {
  const offsite = setup({ hostname, choice: 'granted' });
  assert.equal(offsite.scripts.length, 0);
  assert.equal(offsite.window.atlasAnalytics, undefined);
  assert.deepEqual(offsite.events, []);
}
console.log('Analytics checks passed: opt-in, rejection, revocation, GPC, production guard, sanitized URLs, catalog, video and Editions events.');
