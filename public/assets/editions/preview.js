// The poster and both links remain usable without scripting.
(() => {
  const wrap = document.querySelector('.ed-wrap');
  const tile = wrap.querySelector('.ed-tile');
  const desktop = wrap.querySelector('.ed-bloom');
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const consent = document.getElementById('atlas-analytics-panel');
  const welcome = document.getElementById('welcome');

  // A dismissed preview stays closed until a fresh hover or keyboard visit.
  function reset() { delete wrap.dataset.dismissed; }
  wrap.addEventListener('mouseenter', reset);
  wrap.addEventListener('focusin', e => {
    if (!wrap.contains(e.relatedTarget)) reset();
  });
  tile.addEventListener('keydown', e => {
    if (e.key !== 'ArrowDown') return;
    e.preventDefault();
    reset();
    desktop.querySelector('.ed-product').focus();
  });
  document.addEventListener('keydown', e => {
    if (e.key !== 'Escape' || getComputedStyle(desktop).visibility !== 'visible' ||
        !desktop.getClientRects().length) return;
    e.preventDefault();
    e.stopPropagation();
    if (desktop.contains(document.activeElement)) tile.focus();
    wrap.dataset.dismissed = '';
    sync();
  }, true);

  const cards = [...document.querySelectorAll('.ed-card')];
  const inView = new Set();
  const viewed = new Set();
  const timers = new Map();
  function countView(card) {
    if (!viewed.has(card) && window.atlasAnalytics?.('view_promotion', card.dataset.slot)) viewed.add(card);
  }
  function visible(card) {
    return !document.hidden && inView.has(card) && card.getClientRects().length &&
      getComputedStyle(card).visibility === 'visible' &&
      (!welcome || welcome.hidden) && (!consent || consent.hidden);
  }
  function sync() {
    for (const card of cards) {
      const active = visible(card);
      const video = card.querySelector('video');
      const toggle = card.querySelector('.ed-motion');
      // Assign the video source only on first exposure. A reduced-motion
      // visit sees a still, and switching that preference stops playback.
      if (active && !reduced.matches && !toggle.classList.contains('paused')) {
        if (!video.src) video.src = video.dataset.src;
        if (video.paused) video.play().catch(error => {
          if (error.name !== 'NotAllowedError') return;
          toggle.classList.add('paused');
          toggle.setAttribute('aria-label', 'Play mug animation');
          toggle.hidden = reduced.matches;
        });
      } else {
        video.pause();
      }
      toggle.hidden = reduced.matches || (!video.readyState && !toggle.classList.contains('paused'));
      if (!active) {
        clearTimeout(timers.get(card));
        timers.delete(card);
      } else if (!viewed.has(card) && !timers.has(card)) {
        timers.set(card, setTimeout(() => {
          timers.delete(card);
          if (visible(card)) countView(card);
        }, 1000));
      }
    }
  }

  // The closed flyout can still intersect the viewport. Use actual CSS
  // visibility and a one-second, half-card threshold for consented views.
  const observer = 'IntersectionObserver' in window ? new IntersectionObserver(entries => {
    for (const entry of entries) {
      if (entry.intersectionRatio >= .5) inView.add(entry.target);
      else inView.delete(entry.target);
    }
    sync();
  }, { threshold: .5 }) : null;
  for (const card of cards) {
    observer?.observe(card);
    const product = card.querySelector('.ed-product');
    function select(event) {
      if (event.type === 'auxclick' && event.button !== 1) return;
      countView(card);
      window.atlasAnalytics?.('select_promotion', card.dataset.slot);
    }
    product.addEventListener('click', select);
    product.addEventListener('auxclick', select);
    const video = card.querySelector('video');
    const toggle = card.querySelector('.ed-motion');
    const turn = card.querySelector('.ed-turn');
    const still = card.querySelector('.ed-still');
    function setPaused(paused) {
      if (still && !paused) still.hidden = true;
      toggle.classList.toggle('paused', paused);
      toggle.setAttribute('aria-label', (paused ? 'Play' : 'Pause') + ' mug animation');
      sync();
    }
    video.addEventListener('playing', () => { toggle.hidden = reduced.matches; });
    toggle.addEventListener('click', () => setPaused(!toggle.classList.contains('paused')));
    if (turn) {
      // Use the two exact end views from the render. No seek or autoplay
      // permission is needed, even on a phone set to reduce motion.
      turn.hidden = false;
      still.addEventListener('error', () => { still.hidden = true; turn.hidden = true; });
      turn.addEventListener('click', () => {
        const phase = video.currentTime / video.duration;
        const compass = still.hidden ? phase >= .25 && phase < .75 : still.dataset.side === 'compass';
        setPaused(true);
        still.dataset.side = compass ? 'sunrise' : 'compass';
        still.alt = compass ? 'Sunrise over the stone doorway' : 'Eight-petal compass on the reverse';
        still.src = compass ? video.poster : still.dataset.compass;
        still.hidden = false;
      });
    }
  }

  for (const type of ['mouseenter', 'mouseleave', 'focusin', 'focusout']) {
    wrap.addEventListener(type, () => requestAnimationFrame(sync));
  }
  const panels = new MutationObserver(sync);
  for (const panel of [welcome, consent]) {
    if (panel) panels.observe(panel, { attributes: true, attributeFilter: ['hidden'] });
  }
  reduced.addEventListener('change', sync);
  document.addEventListener('atlas-analytics-started', sync);
  document.addEventListener('visibilitychange', sync);
  window.addEventListener('pageshow', sync);
})();
