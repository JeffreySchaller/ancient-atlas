// Keep the collection links year-round. Retire the dated feature at midnight Pacific.
(() => {
  const end = Date.parse('2026-12-26T00:00:00-08:00');
  const template = document.getElementById('meditation-day');
  if (!template || Date.now() >= end) return;
  const cards = [];
  for (const slot of ['.wc-card .wc-go', '#sidebar-controls .search-wrap', '.mf-hero-brand']) {
    const anchor = document.querySelector(slot);
    if (!anchor) continue;
    const card = template.content.firstElementChild.cloneNode(true);
    anchor.after(card);
    cards.push(card);
  }

  function retire() {
    if (Date.now() < end) return;
    cards.forEach(card => card.remove());
    window.removeEventListener('pageshow', retire);
    document.removeEventListener('visibilitychange', retire);
  }
  window.addEventListener('pageshow', retire);
  document.addEventListener('visibilitychange', retire);
  setTimeout(retire, Math.max(0, end - Date.now()));
})();
