/* Menú lateral de Brújula: una sola fuente de verdad para todas las páginas.
   Cada entrada: [nombre, ruta, icono, esMaqueta]. Una cadena suelta es el título de un grupo. */
(function () {
  var KEY = 'brujula-menu', root = document.documentElement;
  var I = function (d) { return '<svg viewBox="0 0 24 24" aria-hidden="true">' + d + '</svg>'; };
  var ITEMS = [
    'Mercados',
    ['Panel', '/brujula/', I('<rect x="3" y="3" width="7" height="9" rx="1.5"/><rect x="14" y="3" width="7" height="5" rx="1.5"/><rect x="14" y="12" width="7" height="9" rx="1.5"/><rect x="3" y="16" width="7" height="5" rx="1.5"/>')],
    ['Macro', '/brujula/macro/', I('<path d="M3 20h18M6 20v-6M11 20V8M16 20v-9M21 20V4"/>')],
    ['IBEX 35', '/brujula/ibex/', I('<path d="M3 17l6-6 4 4 8-8"/><path d="M15 7h6v6"/>')],
    ['Bancos', '/brujula/bancos/', I('<path d="M3 20h18M5 20V10M9.5 20V10M14.5 20V10M19 20V10M3 10l9-6 9 6z"/>')],
    ['Oro', '/brujula/oro/', I('<path d="M8 5h8l2 6H6zM3 13h7l1.500 6h-10zM14 13h7l1.500 6h-10z"/>')],
    'Empresas y poder',
    ['Empresas', '/brujula/empresas/', I('<path d="M4 21V7l8-4 8 4v14M9 21v-6h6v6M8 10h.01M12 10h.01M16 10h.01"/>')],
    ['Patrimonios', '/brujula/patrimonios/', I('<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20c0-3.6 2.9-6 6.5-6s6.5 2.4 6.5 6"/><path d="M17 7v6M14.5 9.5h5"/>')],
    ['Mapa de sedes', '/brujula/mapa-sedes/', I('<path d="M12 21s-7-6.2-7-11a7 7 0 0 1 14 0c0 4.8-7 11-7 11z"/><circle cx="12" cy="10" r="2.5"/>'), true],
    'Estado',
    ['Presupuestos', '/brujula/presupuestos/', I('<rect x="4" y="3" width="16" height="18" rx="2"/><path d="M8 8h8M8 12h8M8 16h5"/>'), true],
    ['Pensiones', '/brujula/pensiones/', I('<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>'), true],
    ['Ayudas', '/brujula/ayudas/', I('<path d="M12 21s-8-4.6-8-11a4.5 4.5 0 0 1 8-2.8A4.5 4.5 0 0 1 20 10c0 6.4-8 11-8 11z"/>'), true],
    ['Sindicatos', '/brujula/sindicatos/', I('<path d="M3 20c0-3.2 2.7-5.5 6-5.5s6 2.300 6 5.500M9 11.500a3.500 3.500 0 1 0 0-7 3.500 3.500 0 0 0 0 7zM17 11a3 3 0 1 0 0-6M18 14.700c2 .6 3.500 2.300 3.500 5.300"/>'), true],
    ['Economía Sumergida', '/brujula/economia-sumergida/', I('<path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2m-2 15h4v4h-4zm0-5h4v3h-4zm0-5h4v3h-4z"/>'), true],
    ['Trabajadores', '/brujula/trabajadores/', I('<path d="M11 11a2 2 0 1 1 4 0 2 2 0 0 1-4 0zM7 14s1.5-1.5 5-1.5 5 1.5 5 1.5M5 20h14a2 2 0 0 0 2-2v-2M3 20h2a2 2 0 0 0 2-2v-2"/>'), true],
    ['Empleo público', '/brujula/funcionarios/', I('<rect x="3" y="7" width="18" height="13" rx="2"/><path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2M3 13h18M12 12v2"/>')],
    ['SMI y salarios', '/brujula/smi/', I('<path d="M3 20h18"/><path d="M5 16l4-5 4 3 6-8"/><path d="M5 20v-3M19 20V9"/>')],
    ['Vivienda', '/brujula/vivienda/', I('<path d="M3 12l9-9 9 9M5 10v11a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-11M9 15h6v6H9z"/>'), true],
    ['Energía', '/brujula/energia/', I('<path d="M13 2L3 14h9l-1 8 10-12h-9l1-8z"/>'), true],
    ['Educación', '/brujula/educacion/', I('<path d="M4 6h16M4 6L12 2l8 4M4 6v12a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V6M9 10h6M9 14h6"/>'), true],
    'Población',
    ['Población', '/brujula/poblacion/', I('<circle cx="8" cy="8" r="3"/><circle cx="17" cy="9" r="2.500"/><path d="M2 20c0-3.300 2.700-6 6-6s6 2.700 6 6M15.500 14.200c3.500-.6 6.500 1.800 6.500 5.300"/>')],
    ['Causas de muerte', '/brujula/mortalidad/', I('<path d="M3 12h4l2-6 4 12 2-6h6"/>')],
    ['Virus', '/brujula/virus/', I('<circle cx="12" cy="12" r="5"/><path d="M12 3v4M12 17v4M3 12h4M17 12h4M5.600 5.600l2.800 2.800M15.600 15.600l2.800 2.800M18.400 5.600l-2.800 2.800M8.400 15.600l-2.800 2.800"/>')],
    'Territorio',
    ['Territorios', '/brujula/territorios/', I('<path d="M4 7l5-3 6 3 5-3v13l-5 3-6-3-5 3z"/><path d="M9 4v13M15 7v13"/>'), true],
    ['Inmigración', '/brujula/inmigracion/', I('<path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2m0 3c1.66 0 3 1.34 3 3s-1.34 3-3 3-3-1.34-3-3 1.34-3 3-3m0 14.2c-2.5 0-4.71-1.28-6-3.22.03-1.99 4-3.08 6-3.08 1.99 0 5.97 1.09 6 3.08-1.29 1.94-3.5 3.22-6 3.22"/>'), true],
    'Internacional',
    ['Comparativas', '/brujula/comparativas/', I('<path d="M3 12h18M3 6h18M3 18h18M9 9v6M12 9v6M15 9v6"/>'), true]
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
    var li = document.createElement('li');
    if (typeof it === 'string') {
      li.className = 'sb-grp'; li.setAttribute('role', 'presentation');
      li.innerHTML = '<span class="lb">' + it + '</span><hr>';
      ul.appendChild(li); return;
    }
    var cur = it[1] === '/brujula/' ? path === '/brujula/' : path.indexOf(it[1]) === 0;
    li.innerHTML = '<a href="' + it[1] + '" title="' + it[0] + (it[3] ? ' (maqueta)' : '') + '"' + (cur ? ' aria-current="page"' : '') + '>' + it[2] +
      '<span class="lb">' + it[0] + '</span>' + (it[3] ? '<em class="mk lb">maqueta</em>' : '') + '</a>';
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
    window.dispatchEvent(new Event('resize')); // para que Chart.js y Leaflet recalculen su tamaño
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
