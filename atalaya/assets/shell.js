/* Menú lateral de Atalaya: una sola fuente de verdad para todas las páginas. */
(function () {
  var KEY = 'atalaya-menu', root = document.documentElement;
  var I = function (d) { return '<svg viewBox="0 0 24 24" aria-hidden="true">' + d + '</svg>'; };
  var ITEMS = [
    ['Panel', '/atalaya/', I('<rect x="3" y="3" width="7" height="9" rx="1.5"/><rect x="14" y="3" width="7" height="5" rx="1.5"/><rect x="14" y="12" width="7" height="9" rx="1.5"/><rect x="3" y="16" width="7" height="5" rx="1.5"/>')],
    ['Escenarios', '/atalaya/escenarios/', I('<path d="M4 6h10M18 6h2M4 12h2M10 12h10M4 18h12M20 18h0"/><circle cx="16" cy="6" r="2"/><circle cx="8" cy="12" r="2"/><circle cx="18" cy="18" r="2"/>')],
    ['Partidos', '/atalaya/partidos/', I('<path d="M5 21V8l7-5 7 5v13M3 21h18M9 21v-6h6v6M12 10h0"/>')],
    ['Políticos', '/atalaya/politicos/', I('<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20c0-3.6 2.9-6 6.5-6s6.5 2.4 6.5 6"/><path d="M16 4.6a3.5 3.5 0 0 1 0 6.8M18 14.5c2 .7 3.5 2.4 3.5 5.5"/>')],
    ['Programas', '/atalaya/programas/', I('<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5M9 14l2 2 4-4"/>')],
    ['Compromisos', '/atalaya/compromisos/', I('<rect x="4" y="3" width="16" height="18" rx="2"/><path d="M8 8l1.5 1.5L12 7M8 14l1.5 1.5L12 13M14 8.5h3M14 14.5h3"/>')],
    ['Debates', '/atalaya/debates/', I('<path d="M4 5h11a1 1 0 0 1 1 1v7a1 1 0 0 1-1 1H9l-4 3v-3H4a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1z"/><path d="M19 9h1a1 1 0 0 1 1 1v7a1 1 0 0 1-1 1h-1v3l-4-3h-4"/>')],
    ['Tendencias', '/atalaya/tendencias/', I('<path d="M3 17l6-6 4 4 8-8"/><path d="M15 7h6v6"/>')],
    ['Medios', '/atalaya/medios/', I('<path d="M4 5h13a1 1 0 0 1 1 1v13H6a2 2 0 0 1-2-2zM18 9h2a1 1 0 0 1 1 1v7a2 2 0 0 1-2 2M8 9h6M8 13h6M8 16h4"/>')],
    ['Red', '/atalaya/red/', I('<circle cx="6" cy="6" r="2.5"/><circle cx="18" cy="8" r="2.5"/><circle cx="9" cy="18" r="2.5"/><path d="M8 7l8 1M7 8l2 8M17 10l-6 7"/>')],
    ['Mensajería', '/atalaya/mensajeria/', I('<path d="M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.6A8 8 0 1 1 21 12z"/><path d="M9 11h6M9 14h4"/>')],
    ['Embudo', '/atalaya/embudo/', I('<path d="M3 5h18l-7 8v5l-4 2v-7z"/>')],
    ['Verificaciones', '/atalaya/verificaciones/', I('<path d="M12 3l8 3v6c0 4.5-3.2 8-8 9-4.8-1-8-4.5-8-9V6z"/><path d="M8.5 12l2.5 2.5 4.5-5"/>')],
    ['CIS', '/atalaya/cis/', I('<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/><circle cx="19" cy="6" r="2"/>')],
    ['Preocupaciones', '/atalaya/preocupaciones/', I('<path d="M12 3l9 16H3z"/><path d="M12 10v4M12 17h0"/>')],
    ['Encuestas', '/atalaya/encuestas/', I('<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>')],
    ['Congreso', '/atalaya/congreso/', I('<path d="M3 20h18M5 20V10M9.5 20V10M14.5 20V10M19 20V10M3 10l9-6 9 6z"/>')],
    ['Actividad parlamentaria', '/atalaya/actividad-parlamentaria/', I('<path d="M4 20V13M9 20V8M14 20v-5M19 20V5M2 20h20"/><circle cx="19" cy="5" r="0"/>')],
    ['Senado', '/atalaya/senado/', I('<path d="M4 20h16M6 20v-8a6 6 0 0 1 12 0v8M12 6V3M9 20v-6M15 20v-6"/>')],
    ['Parlamento Europeo', '/atalaya/europarlamento/', I('<circle cx="12" cy="12" r="8.5"/><path d="M12 5l.9 1.9 2.1.3-1.5 1.5.4 2.1-1.9-1-1.9 1 .4-2.1L9 7.2l2.1-.3zM12 15v3"/>')],
    ['Nombramientos', '/atalaya/nombramientos/', I('<circle cx="12" cy="7" r="3"/><path d="M6 20c0-3.3 2.7-6 6-6s6 2.7 6 6"/><path d="M4 4l2 2M20 4l-2 2M12 1v2"/>')],
    ["Ley d'Hondt", '/atalaya/ley-dhont/', I('<path d="M4 20V9M10 20V4M16 20v-6M22 20H2"/><path d="M13 8l3-3 3 3"/>')],
    ['Voto CERA', '/atalaya/cera/', I('<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18"/>')]
  ];
  var small = window.matchMedia && matchMedia('(max-width:700px)').matches, saved = null;
  try { saved = localStorage.getItem(KEY); } catch (e) {}
  if (saved === 'c' || (saved === null && small)) root.classList.add('sb-c');

  var path = location.pathname.replace(/index\.html$/, '');
  var nav = document.createElement('nav');
  nav.className = 'sb'; nav.setAttribute('aria-label', 'Principal');
  nav.innerHTML = '<a class="sb-brand" href="/atalaya/" aria-label="Atalaya, inicio"><i></i><span>ATALAYA</span></a><ul class="sb-list"></ul>' +
    '<div class="sb-foot"><button class="sb-tog" type="button" aria-expanded="true">' + I('<path d="M15 6l-6 6 6 6"/>') + '<span class="lb">Contraer menú</span></button></div>';
  var ul = nav.querySelector('ul');
  // Bloques del menú: el que contiene la página actual se abre solo; el resto se recuerda en localStorage.
  var GROUPS = [
    [null, ['Panel']],
    ['Elecciones', ['Escenarios', 'Encuestas', 'CIS', 'Tendencias', 'Embudo', "Ley d'Hondt", 'Voto CERA']],
    ['Instituciones', ['Congreso', 'Actividad parlamentaria', 'Senado', 'Parlamento Europeo', 'Nombramientos']],
    ['Partidos y personas', ['Partidos', 'Políticos', 'Programas', 'Compromisos', 'Debates', 'Red']],
    ['Opinión y medios', ['Medios', 'Mensajería', 'Preocupaciones', 'Verificaciones']]
  ];
  var byName = {}; ITEMS.forEach(function (it) { byName[it[0]] = it; });
  var GKEY = 'atalaya-menu-bloques', open = {};
  try { open = JSON.parse(localStorage.getItem(GKEY) || '{}') || {}; } catch (e) {}
  function link(it) {
    var cur = it[1] === '/atalaya/' ? path === '/atalaya/' : path.indexOf(it[1]) === 0;
    return { cur: cur, html: '<a href="' + it[1] + '" title="' + it[0] + '"' + (cur ? ' aria-current="page"' : '') + '>' + it[2] + '<span class="lb">' + it[0] + '</span></a>' };
  }
  GROUPS.forEach(function (g, gi) {
    var items = g[1].map(function (n) { return byName[n]; }).filter(Boolean).map(link), li = document.createElement('li');
    if (!g[0]) { li.innerHTML = items.map(function (x) { return x.html; }).join(''); ul.appendChild(li); return; }
    var has = items.some(function (x) { return x.cur; }), isOpen = has || open[g[0]] === true;
    li.className = 'sb-g' + (isOpen ? ' on' : '');
    li.innerHTML = '<button type="button" class="sb-gh" aria-expanded="' + isOpen + '"><span class="lb">' + g[0] + '</span><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg></button><div class="sb-gb">' + items.map(function (x) { return x.html; }).join('') + '</div>';
    li.querySelector('.sb-gh').addEventListener('click', function () {
      var o = li.classList.toggle('on'); this.setAttribute('aria-expanded', String(o)); open[g[0]] = o;
      try { localStorage.setItem(GKEY, JSON.stringify(open)); } catch (e) {}
    });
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
    window.dispatchEvent(new Event('resize')); // para que Leaflet y Chart.js recalculen su tamaño
    setTimeout(function () { window.dispatchEvent(new Event('resize')); }, 250);
  });
  document.body.insertBefore(nav, document.body.firstChild);
  // Pie común: Fichas y Privacidad. /atalaya/fuentes/ existe pero no se enlaza (uso privado).
  // Este script se carga al principio del <body>: el pie se añade cuando el documento está completo, para que quede al final.
  function pie() {
    var pf = document.createElement('footer');
    pf.className = 'pf';
    pf.innerHTML = '<a href="/atalaya/fichas/">Fichas</a><a href="/atalaya/autor/">Autor</a><a href="/atalaya/privacidad/">Privacidad</a>';
    document.body.appendChild(pf);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', pie); else pie();
  sync();
})();
