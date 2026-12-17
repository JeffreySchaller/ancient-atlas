// Replay both date boundaries, including pages left open through the test.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';

const source = fs.readFileSync(new URL('../public/assets/js/winter-mug.js', import.meta.url), 'utf8');
const html = fs.readFileSync(new URL('../public/index.html', import.meta.url), 'utf8');
function element(slot) {
  const listeners = {};
  return {
    dataset: { slot },
    addEventListener(type, fn) { listeners[type] = fn; },
    fire(type, button) { listeners[type]({ type, button }); },
    replaceWith(el) { shown[slot] = el; }
  };
}

const start = Date.parse('2026-12-18T08:00:00Z');
const end = start + 28 * 86400000;
let now = start - 1, allowed = false, desktopOpen = false, observe;
const timers = new Map(), seen = [], slots = ['atlas_desktop', 'atlas_mobile'];
const offers = slots.map(element), normal = slots.map(element);
const shown = Object.fromEntries(slots.map((slot, i) => [slot, normal[i]]));
for (const slot of slots) {
  const url = new URL(html.match(new RegExp('data-slot="' + slot + '" href="([^"]+)"'))[1].replaceAll('&amp;', '&'));
  assert.equal(url.origin + url.pathname, 'https://editions.theancientatlas.com/products/the-mammoth-portrait-mug');
  assert.deepEqual(Object.fromEntries(url.searchParams), {
    utm_source: 'atlas', utm_medium: 'referral', utm_campaign: 'winter_mug', utm_content: slot
  });
}
const wrapper = normal[0].parentElement = element();
const document = Object.assign(element(), {
  hidden: false,
  getElementById: id => id === 'winter-mug' ? { content: { children: offers } } : null,
  querySelector: query => ({ '.ed-wrap .ed-bloom': normal[0], '.mf-ed-strip': normal[1] })[query]
});
class IntersectionObserver {
  constructor(fn) { observe = (i, ratio) => fn([{ target: offers[i], intersectionRatio: ratio }]); }
  observe() {}
  unobserve() {}
}
const window = Object.assign(element(), { IntersectionObserver, atlasAnalytics(event, slot) {
  if (!allowed) return;
  seen.push([event, slot]);
  return true;
} });
function advance(ms) {
  now += ms;
  for (const [fn, due] of [...timers]) if (due <= now) { timers.delete(fn); fn(); }
}
vm.runInNewContext(source, {
  document, window, IntersectionObserver, Date: { parse: Date.parse, now: () => now },
  requestAnimationFrame: fn => fn(), setTimeout(fn, ms) { timers.set(fn, now + ms); return fn; },
  clearTimeout: fn => timers.delete(fn),
  getComputedStyle: el => ({ visibility: el === offers[0] && !desktopOpen ? 'hidden' : 'visible' })
});
assert.deepEqual(Object.values(shown), normal);
advance(1);
assert.deepEqual(Object.values(shown), offers);
observe(0, 1);
observe(1, 0.5);
advance(1100);
assert.deepEqual(seen, []);
allowed = true;
document.fire('atlas-analytics-started');
advance(600);
observe(1, 0.4);
advance(1000);
assert.deepEqual(seen, []);
observe(1, 1);
advance(1000);
observe(1, 0);
observe(1, 1);
advance(1200);
assert.deepEqual(seen, [['view_promotion', 'atlas_mobile']]);
desktopOpen = true;
wrapper.fire('mouseenter');
advance(400);
desktopOpen = false;
wrapper.fire('mouseleave');
advance(1000);
assert.equal(seen.length, 1);
desktopOpen = true;
wrapper.fire('focusin');
offers[0].fire('click');
advance(1100);
assert.deepEqual(seen.slice(1), [['view_promotion','atlas_desktop'], ['select_promotion','atlas_desktop']]);
now = end - 1;
window.fire('pageshow');
assert.deepEqual(Object.values(shown), offers);
advance(1);
assert.deepEqual(Object.values(shown), normal);
offers[1].fire('click');
assert.equal(seen.length, 3);
console.log('Mug dates, placements, opt-in, visibility, deduplication, click and restoration checks passed.');
