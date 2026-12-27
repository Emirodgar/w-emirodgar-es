/* Menú lateral de Brújula: una sola fuente de verdad para todas las páginas.
   Cada grupo: [nombre, icono, [[panel, ruta], ...]]. Solo hay un grupo abierto a la vez; al cargar, el de la página actual.
   Estados: abierto; plegado (clase sb-c, solo iconos), y plegado pero abierto un momento por encima de la página (sb-c y sb-t). */
(function () {
  var KEY = 'brujula-menu', root = document.documentElement;
  var I = function (d) { return '<svg viewBox="0 0 24 24" aria-hidden="true">' + d + '</svg>'; };
  var PANEL = I('<rect x="3" y="3" width="7" height="9" rx="1.5"/><rect x="14" y="3" width="7" height="5" rx="1.5"/><rect x="14" y="12" width="7" height="9" rx="1.5"/><rect x="3" y="16" width="7" height="5" rx="1.5"/>');
  var GRUPOS = [
    ['Economía y mercados', I('<path d="M3 20h18M6 20v-6M11 20V8M16 20v-9M21 20V4"/>'),
      [['Macro', '/brujula/macro/'], ['España, UE y G7', '/brujula/comparativas/'], ['IBEX 35', '/brujula/ibex/'], ['Bancos', '/brujula/bancos/'], ['Oro', '/brujula/oro/']]],
    ['Empresas', I('<path d="M4 21V7l8-4 8 4v14M9 21v-6h6v6M8 10h.01M12 10h.01M16 10h.01"/>'),
      [['Grandes empresas', '/brujula/empresas/'], ['Patrimonios', '/brujula/patrimonios/'], ['Mapa de sedes', '/brujula/mapa-sedes/']]],
    ['Empleo', I('<rect x="3" y="7" width="18" height="13" rx="2"/><path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2M3 13h18M12 12v2"/>'),
      [['Trabajadores', '/brujula/trabajadores/'], ['Empleo público', '/brujula/funcionarios/'], ['SMI y salarios', '/brujula/smi/'], ['Sindicatos', '/brujula/sindicatos/']]],
    ['Cuentas públicas', I('<rect x="4" y="3" width="16" height="18" rx="2"/><path d="M8 8h8M8 12h8M8 16h5"/>'),
      [['Presupuestos', '/brujula/presupuestos/'], ['Pensiones', '/brujula/pensiones/'], ['Ayudas', '/brujula/ayudas/'], ['Territorios', '/brujula/territorios/'], ['Economía sumergida', '/brujula/economia-sumergida/']]],
    ['Vivienda y energía', I('<path d="M3 12l9-9 9 9M5 10v11a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-11M9 15h6v6H9z"/>'),
      [['Vivienda', '/brujula/vivienda/'], ['Energía', '/brujula/energia/']]],
    ['Población y sociedad', I('<circle cx="8" cy="8" r="3"/><circle cx="17" cy="9" r="2.500"/><path d="M2 20c0-3.300 2.700-6 6-6s6 2.700 6 6M15.500 14.200c3.500-.6 6.500 1.800 6.500 5.300"/>'),
      [['Población', '/brujula/poblacion/'], ['Inmigración', '/brujula/inmigracion/'], ['Educación', '/brujula/educacion/'], ['Causas de muerte', '/brujula/mortalidad/'], ['Virus', '/brujula/virus/']]]
  ];
  var movil = window.matchMedia ? matchMedia('(max-width:700px)') : { matches: false }, saved = null;
  try { saved = localStorage.getItem(KEY); } catch (e) {}
  if (saved === 'c' || movil.matches) root.classList.add('sb-c'); // en el móvil empieza siempre plegado, para no tapar la página

  var path = location.pathname.replace(/index\.html$/, '');
  var enlace = function (nombre, ruta, icono) {
    return '<a href="' + ruta + '"' + (path === ruta ? ' aria-current="page"' : '') + (icono ? ' title="' + nombre + '" aria-label="' + nombre + '"' : '') + '>' + (icono || '') + '<span class="lb">' + nombre + '</span></a>';
  };
  var nav = document.createElement('nav');
  nav.className = 'sb'; nav.setAttribute('aria-label', 'Principal');
  nav.innerHTML = '<a class="sb-brand" href="/brujula/" aria-label="Brújula, inicio"><i></i><span class="lb">BRÚJULA</span></a><ul class="sb-list"><li>' + enlace('Panel', '/brujula/', PANEL) + '</li>' +
    GRUPOS.map(function (g, i) {
      var actual = g[2].some(function (p) { return p[1] === path; });
      return '<li><button class="sb-g' + (actual ? ' act' : '') + '" type="button" aria-expanded="' + actual + '" aria-controls="sb-' + i + '" aria-label="' + g[0] + '" title="' + g[0] + '">' + g[1] + '<span class="lb">' + g[0] + '</span>' + I('<path d="M9 6l6 6-6 6"/>') + '</button>' +
        '<ul class="sb-sub" id="sb-' + i + '"' + (actual ? '' : ' hidden') + '>' + g[2].map(function (p) { return '<li>' + enlace(p[0], p[1]) + '</li>'; }).join('') + '</ul></li>';
    }).join('') + '</ul>' +
    '<div class="sb-foot"><button class="sb-tog" type="button">' + I('<path d="M15 6l-6 6 6 6"/>') + '<span class="lb">Contraer menú</span></button></div>';

  var tog = nav.querySelector('.sb-tog'), botones = nav.querySelectorAll('.sb-g');
  var plegado = function () { return root.classList.contains('sb-c') && !root.classList.contains('sb-t'); };
  function sync() {
    var t = plegado() ? 'Expandir menú' : 'Contraer menú';
    tog.setAttribute('aria-expanded', String(!plegado())); tog.title = t; tog.setAttribute('aria-label', t);
  }
  function temporal(si) { root.classList.toggle('sb-t', si); sync(); }
  function abre(b, si) { b.setAttribute('aria-expanded', String(si)); document.getElementById(b.getAttribute('aria-controls')).hidden = !si; }
  botones.forEach(function (b) {
    b.addEventListener('click', function () {
      var si = plegado() || b.getAttribute('aria-expanded') !== 'true'; // desde los iconos, el grupo pulsado siempre se abre
      if (plegado()) temporal(true);
      botones.forEach(function (x) { abre(x, x === b && si); });
    });
  });
  tog.addEventListener('click', function () {
    if (root.classList.contains('sb-t')) return temporal(false);
    if (movil.matches) return temporal(true);
    root.classList.toggle('sb-c');
    try { localStorage.setItem(KEY, root.classList.contains('sb-c') ? 'c' : 'o'); } catch (e) {}
    sync();
    window.dispatchEvent(new Event('resize')); // para que Chart.js y Leaflet recalculen su tamaño
    setTimeout(function () { window.dispatchEvent(new Event('resize')); }, 250);
  });
  document.addEventListener('click', function (e) { if (root.classList.contains('sb-t') && !nav.contains(e.target)) temporal(false); });
  document.addEventListener('keydown', function (e) {
    if (e.key !== 'Escape' || !root.classList.contains('sb-t')) return;
    if (document.activeElement && document.activeElement.closest('.sb-sub')) document.activeElement.closest('.sb-sub').previousElementSibling.focus(); // el foco no se queda en un enlace oculto
    temporal(false);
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
