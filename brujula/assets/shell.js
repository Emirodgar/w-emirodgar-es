/* Menú lateral de Brújula: una sola fuente de verdad para todas las páginas. */
(function () {
  var KEY = 'brujula-menu', root = document.documentElement;
  var I = function (d) { return '<svg viewBox="0 0 24 24" aria-hidden="true">' + d + '</svg>'; };
  var ITEMS = [
    ['Panel', '/brujula/', I('<rect x="3" y="3" width="7" height="9" rx="1.5"/><rect x="14" y="3" width="7" height="5" rx="1.5"/><rect x="14" y="12" width="7" height="9" rx="1.5"/><rect x="3" y="16" width="7" height="5" rx="1.5"/>')],
    ['Macro', '/brujula/macro/', I('<path d="M3 20h18M6 20v-6M11 20V8M16 20v-9M21 20V4"/>')],
    ['IBEX 35', '/brujula/ibex/', I('<path d="M3 17l6-6 4 4 8-8"/><path d="M15 7h6v6"/>')],
    ['Bancos', '/brujula/bancos/', I('<path d="M3 20h18M5 20V10M9.5 20V10M14.5 20V10M19 20V10M3 10l9-6 9 6z"/>')],
    ['Empresas', '/brujula/empresas/', I('<path d="M4 21V7l8-4 8 4v14M9 21v-6h6v6M8 10h.01M12 10h.01M16 10h.01"/>')],
    ['Patrimonios', '/brujula/patrimonios/', I('<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20c0-3.6 2.9-6 6.5-6s6.5 2.4 6.5 6"/><path d="M17 7v6M14.5 9.5h5"/>')]
  ];
  var small = window.matchMedia && matchMedia('(max-width:700px)').matches, saved = null;
  try { saved = localStorage.getItem(KEY); } catch (e) {}
  if (saved === 'c' || (saved === null && small)) root.classList.add('sb-c');

  var path = location.pathname.replace(/index\.html$/, '');
  var nav = document.createElement('nav');
  nav.className = 'sb'; nav.setAttribute('aria-label', 'Principal');
  nav.innerHTML = '<a class="sb-brand" href="/brujula/" aria-label="Brújula, inicio"><i></i><span>BRÚJULA</span></a><ul class="sb-list"></ul>' +
    '<div class="sb-foot"><button class="sb-tog" type="button" aria-expanded="true">' + I('<path d="M15 6l-6 6 6 6"/>') + '<span class="lb">Contraer menú</span></button></div>';
  var ul = nav.querySelector('ul');
  ITEMS.forEach(function (it) {
    var cur = it[1] === '/brujula/' ? path === '/brujula/' : path.indexOf(it[1]) === 0;
    var li = document.createElement('li');
    li.innerHTML = '<a href="' + it[1] + '" title="' + it[0] + '"' + (cur ? ' aria-current="page"' : '') + '>' + it[2] + '<span class="lb">' + it[0] + '</span></a>';
    ul.appendChild(li);
  });
  var tog = nav.querySelector('.sb-tog');
  function sync() {
    var c = root.classList.contains('sb-c');
    tog.setAttribute('aria-expanded', String(!c));
    tog.title = c ? 'Expandir menú' : 'Contraer menú';
    tog.setAttribute('aria-label', c ? 'Expandir menú' : 'Contraer menú');
  }
  tog.addEventListener('click', function () {
    root.classList.toggle('sb-c');
    try { localStorage.setItem(KEY, root.classList.contains('sb-c') ? 'c' : 'o'); } catch (e) {}
    sync();
    window.dispatchEvent(new Event('resize')); // para que Chart.js recalcule su tamaño
    setTimeout(function () { window.dispatchEvent(new Event('resize')); }, 250);
  });
  document.body.insertBefore(nav, document.body.firstChild);
  function pie() {
    var pf = document.createElement('footer');
    pf.className = 'pf';
    pf.innerHTML = '<a href="/brujula/fichas/">Fichas</a><a href="/brujula/fichas/metodologia/">Metodología</a>';
    document.body.appendChild(pf);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', pie); else pie();
  sync();
})();
