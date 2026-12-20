// A film starts only when a visitor chooses it. Following a link opens its poster.
const viewer = document.querySelector('dialog');
const screenArea = document.querySelector('#screen');
const entries = new Map();
const find = selector => viewer.querySelector(selector);

for (const article of document.querySelectorAll('article[data-key]')) {
  const anchor = article.querySelector('a');
  const url = new URL(anchor.href);
  const vertical = url.pathname.startsWith('/shorts/');
  const film = {
    ...article.dataset, vertical, url, id:vertical ? url.pathname.split('/').pop() : url.searchParams.get('v'),
    title:article.dataset.title || article.querySelector('h2,h3').textContent,
    image:article.querySelector('img')
  };
  entries.set(film.key,film);
  anchor.dataset.open = film.key;
}

function launch(film) {
  const frame = document.createElement('iframe');
  frame.title = film.title;
  frame.allow = 'autoplay; encrypted-media; picture-in-picture; fullscreen';
  frame.allowFullscreen = true;
  frame.referrerPolicy = 'strict-origin-when-cross-origin';
  frame.src = 'https://www.youtube-nocookie.com/embed/' + film.id + '?autoplay=1&rel=0&playsinline=1';
  screenArea.replaceChildren(frame);
}

function show(film, play) {
  viewer.classList.toggle('portrait',film.vertical);
  find('#view-format').textContent = (film.vertical ? 'Short' : 'Film') + ' · ' + film.time;
  find('#view-title').textContent = film.title;
  find('#view-type').textContent = film.type;
  find('#view-place').textContent = film.place;
  find('#view-after').textContent = film.after;
  find('#map').href = 'https://theancientatlas.com/?site=' + encodeURIComponent(film.site);
  find('#map').textContent = 'Explore ' + film.site + ' ↗';
  find('#youtube').href = film.url;
  const related = find('.related');
  const caption = document.createElement('small');
  caption.textContent = film.vertical ? 'Have a little longer?' : 'Another way to visit';
  related.replaceChildren(caption);
  for (const key of film.pair.split(' ')) {
    const next = entries.get(key);
    const link = document.createElement('a');
    link.dataset.open = key;
    link.href = next.url;
    const choice = next.key === 'noticing' ? 'With Jeff’s voice' :
      next.key === 'stone-and-sky' ? 'Music only' : '';
    const title = document.createElement('span');
    title.textContent = next.title + (next.vertical ? ' · Short' : '');
    if (choice) {
      const mode = document.createElement('small');
      mode.textContent = choice;
      title.append(mode);
    }
    link.append(title);
    const duration = document.createElement('span');
    duration.textContent = next.time + ' →';
    link.append(duration);
    related.append(link);
  }
  const button = document.createElement('button');
  button.type = 'button';
  button.setAttribute('aria-label','Play ' + film.title);
  const icon = document.createElement('span');
  icon.className = 'play';
  const poster = film.image.cloneNode();
  poster.loading = 'eager';
  button.append(poster,icon);
  button.onclick = () => launch(film);
  screenArea.replaceChildren(button);
  if (!viewer.open) viewer.showModal();
  viewer.scrollTop = 0;
  find('.notes').scrollTop = 0;
  find('.close').focus({preventScroll:true});
  if (play) launch(film);
}

// One history entry per viewing session so Back returns to the same shelf.
function hide() {
  screenArea.replaceChildren();
  viewer.close();
}
function closeViewer() {
  if (history.state?.screening) history.back();
  else {
    history.replaceState(null,'',location.pathname + location.search);
    hide();
  }
}
document.addEventListener('click',event => {
  const link = event.target.closest('a[data-open]');
  if (!link || event.button !== 0 || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
  const film = entries.get(link.dataset.open);
  if (!film) return;
  event.preventDefault();
  if (viewer.open) history.replaceState(history.state,'','#'+film.key);
  else history.pushState({screening:true},'','#'+film.key);
  show(film,true);
});
viewer.addEventListener('cancel',event=>{event.preventDefault();closeViewer()});
find('.close').addEventListener('click',closeViewer);
viewer.addEventListener('click',event=>{
  if (event.target !== viewer) return;
  const box = viewer.getBoundingClientRect();
  if (event.clientX < box.left || event.clientX > box.right || event.clientY < box.top || event.clientY > box.bottom) closeViewer();
});
function restore() {
  const film = entries.get(location.hash.slice(1));
  if (film) show(film,false);
  else if (viewer.open) hide();
}
window.addEventListener('hashchange',restore);
restore();
