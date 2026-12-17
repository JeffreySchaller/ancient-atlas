// 28 complete Pacific days. Retain the original links for no-JS visits and after the test.
(() => {
  const start = Date.parse('2026-12-18T00:00:00-08:00');
  const end = Date.parse('2027-01-15T00:00:00-08:00');
  const template = document.getElementById('winter-mug');
  const regular = [document.querySelector('.ed-wrap .ed-bloom'), document.querySelector('.mf-ed-strip')];
  if (!template || regular.some(el => !el)) return;
  const offers = Array.from(template.content.children);
  const viewed = new Set();
  const timers = new Map();
  const inView = new Set();
  let active = false, boundaryTimer;

  function visible(el) {
    return active && !document.hidden && inView.has(el) &&
      getComputedStyle(el).visibility === 'visible';
  }

  function countView(el) {
    if (!viewed.has(el) && window.atlasAnalytics?.('view_promotion', el.dataset.slot)) viewed.add(el);
  }

  // Intersection alone also sees the closed desktop flyout. Require a visible
  // half-card for one second or a deliberate click. Count once per slot per page.
  function observeView(el) {
    if (viewed.has(el)) return;
    if (!visible(el)) {
      clearTimeout(timers.get(el));
      timers.delete(el);
    } else if (!timers.has(el)) {
      timers.set(el, setTimeout(() => {
        timers.delete(el);
        if (visible(el)) countView(el);
      }, 1000));
    }
  }

  const observer = 'IntersectionObserver' in window ? new IntersectionObserver(entries => {
    for (const entry of entries) {
      if (entry.intersectionRatio >= 0.5) inView.add(entry.target);
      else inView.delete(entry.target);
      observeView(entry.target);
    }
  }, { threshold: 0.5 }) : null;
  const wrapper = regular[0].parentElement;
  for (const type of ['mouseenter', 'mouseleave', 'focusin', 'focusout']) {
    wrapper.addEventListener(type, () => requestAnimationFrame(() => observeView(offers[0])));
  }
  document.addEventListener('atlas-analytics-started', () => offers.forEach(observeView));
  for (const el of offers) {
    function select(event) {
      if (!active || Date.now() >= end || (event.type === 'auxclick' && event.button !== 1)) return;
      countView(el);
      window.atlasAnalytics?.('select_promotion', el.dataset.slot);
    }
    el.addEventListener('click', select);
    el.addEventListener('auxclick', select);
  }

  function sync() {
    clearTimeout(boundaryTimer);
    const now = Date.now();
    const enabled = now >= start && now < end;
    if (active !== enabled) {
      active = enabled;
      offers.forEach((el, index) => {
        if (active) {
          regular[index].replaceWith(el);
          observer?.observe(el);
        } else {
          observer?.unobserve(el);
          inView.delete(el);
          el.replaceWith(regular[index]);
        }
      });
    }
    offers.forEach(observeView);
    // A 28-day timeout exceeds the signed 32-bit browser timer limit.
    if (now < end) boundaryTimer = setTimeout(sync, Math.min(86400000, (active ? end : start) - now));
  }
  document.addEventListener('visibilitychange', sync);
  window.addEventListener('pageshow', sync);
  sync();
})();
