const $ = s => document.querySelector(s);
const current = $('#main').dataset.section;
document.querySelectorAll('nav a').forEach(a => {
  if (a.getAttribute('href') === current + '.html') a.setAttribute('aria-current','page');
});
$('.menu').onclick = e => {
  const open = $('#links').classList.toggle('open');
  e.currentTarget.setAttribute('aria-expanded', String(open));
};
const search = $('dialog input');
function results() {
  const terms = search.value.trim().toLowerCase().split(/\s+/);
  const hits = window.remoraPages.filter(p => terms.every(t => p.text.includes(t)));
  $('#hits').replaceChildren(...hits.map(p => {
    const a = document.createElement('a'); a.href = p.url; a.textContent = p.title; return a;
  }));
  if (!hits.length) $('#hits').textContent = 'No entries match your search.';
}
$('.find').onclick = () => { $('dialog').showModal(); search.focus(); results(); };
search.oninput = results;
search.onkeydown = e => {
  if (e.key === 'Escape') { e.preventDefault(); $('dialog').close(); }
  if (e.key === 'Enter') {e.preventDefault(); $('#hits a')?.click();} };
document.addEventListener('keydown', e => {
  if (e.key === '/' && !document.querySelector('dialog[open]') && !e.ctrlKey && !e.metaKey && !e.altKey && !e.target.matches('input,textarea')) {
    e.preventDefault(); $('.find').click();
  }
});
let showing = 0;
const views = [['Station','Charged_station','Complete station'],['Pickup','A5','A5 pickup disk'],['Link','Link_SMA','P1 with SMA port']];
document.querySelectorAll('[data-shift]').forEach(b => b.onclick = () => {
  showing = (showing + Number(b.dataset.shift) + views.length) % views.length;
  const [name, file, desc] = views[showing];
  $('#station').src = 'assets/' + file + '.png'; $('#station').alt = desc + ' · CAD view';
  $('#view-name').textContent = '0' + (showing+1) + ' / 03   ' + name;
});
document.querySelectorAll('.filters button').forEach(b => b.onclick = () => {
  document.querySelectorAll('.filters button').forEach(c=>c.setAttribute('aria-pressed',String(b===c)));
  document.querySelectorAll('.entry').forEach(x => x.hidden = b.dataset.kind !== 'All' && b.dataset.kind !== x.dataset.kind);
  document.querySelectorAll('.day').forEach(d => d.hidden = !d.querySelector('.entry:not([hidden])'));
});
document.querySelectorAll('.legend button').forEach(b => b.onclick = () => {
  const plot = b.closest('figure').querySelector('#' + b.dataset.trace);
  const on = b.getAttribute('aria-pressed') === 'true';
  plot.style.display = on ? 'none' : '';
  b.setAttribute('aria-pressed',String(!on));
});

// Follow the PNG link directly if the browser cannot open a dialog.
if (document.querySelector('.enlarge') && typeof HTMLDialogElement !== 'undefined') {
  const zoom = document.createElement('dialog');
  zoom.className = 'zoom';
  zoom.setAttribute('aria-label','Board preview');
  zoom.innerHTML = '<form method="dialog"><a>Full resolution ↗</a><button autofocus>Close</button></form><img>';
  document.body.append(zoom);
  document.querySelectorAll('.enlarge').forEach(link => link.onclick = event => {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    const img = zoom.querySelector('img');
    img.src = zoom.querySelector('a').href = link.href;
    img.alt = link.querySelector('img').alt;
    zoom.showModal();
  });
  zoom.onclick = event => { if (event.target === zoom) zoom.close(); };
}
