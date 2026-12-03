/* Menú lateral de Argos: una sola fuente de verdad para todas las páginas.
   Cada entrada: [nombre, ruta, icono]. Una cadena suelta es el título de un grupo. */
(function () {
  var KEY = 'argos-menu', root = document.documentElement;
  var I = function (d) { return '<svg viewBox="0 0 24 24" aria-hidden="true">' + d + '</svg>'; };
  var ITEMS = [
    'Operaciones',
    ['Centro de mando', '/argos/', I('<circle cx="12" cy="12" r="3"/><path d="M2 12s3.600-7 10-7 10 7 10 7-3.600 7-10 7-10-7-10-7z"/>')],
    ['Flota y espacio aéreo', '/argos/flota/', I('<path d="M12 12l-7-3M12 12l7-3M12 12l-7 3M12 12l7 3"/><circle cx="5" cy="9" r="2.200"/><circle cx="19" cy="9" r="2.200"/><circle cx="5" cy="15" r="2.200"/><circle cx="19" cy="15" r="2.200"/><rect x="9.500" y="9.500" width="5" height="5" rx="1"/>')],
    ['Mapa de recursos', '/argos/recursos/', I('<path d="M12 21s-7-6.200-7-11a7 7 0 0 1 14 0c0 4.800-7 11-7 11z"/><circle cx="12" cy="10" r="2.500"/>')],
    'Emergencias',
    ['Desaparecidos', '/argos/desaparecidos/', I('<circle cx="11" cy="11" r="7"/><path d="M21 21l-5-5M11 8v6M8 11h6"/>')],
    ['Incendios y medio ambiente', '/argos/incendios/', I('<path d="M12 3c1 4 5 5.500 5 10a5 5 0 0 1-10 0c0-2 1-3 2-4 .5 1.500 1 2 2 2 0-3-.5-5 1-8z"/>')],
    ['Seguimiento de incendios', '/argos/seguimiento-incendios/', I('<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3.500 2"/>')],
    ['Eventos y multitudes', '/argos/eventos/', I('<circle cx="8" cy="8" r="2.500"/><circle cx="16" cy="8" r="2.500"/><path d="M3 19c0-3 2.200-5 5-5s5 2 5 5M13 15c.8-.6 1.800-1 3-1 2.800 0 5 2 5 5"/>')],
    'Territorio',
    ['Agro y cultivos', '/argos/agro/', I('<path d="M12 21V8M12 8c0-3 2-5 5-5 0 3-2 5-5 5zM12 13c0-3-2-5-5-5 0 3 2 5 5 5zM4 21h16"/>')],
    ['Vespa velutina', '/argos/vespa/', I('<path d="M12 3l8 4.500v9L12 21l-8-4.500v-9z"/><path d="M12 3v18M4 7.500l16 9M20 7.500l-16 9"/>')],
    ['Fauna protegida', '/argos/fauna/', I('<circle cx="6.500" cy="10" r="1.800"/><circle cx="11" cy="6.500" r="1.800"/><circle cx="17" cy="8" r="1.800"/><path d="M10 12.500c-3 0-5 3-5 5 0 1.700 1.500 2 3 1.500 1.500-.5 3-.5 4.500 0 1.500.5 3 .2 3-1.500 0-2-2-5-5.500-5z"/>')],
    ['Infraestructuras críticas', '/argos/infraestructuras/', I('<path d="M13 2L5 13h6l-1 9 8-11h-6z"/>')],
    ['Movilidad y trenes', '/argos/movilidad/', I('<rect x="5" y="3" width="14" height="14" rx="3"/><path d="M5 11h14M8 21l2-4M16 21l-2-4M9 14h.01M15 14h.01"/>')],
    'Referencia',
    ['Qué captura un dron', '/argos/datos/', I('<path d="M4 7h16v12H4zM8 7l1.500-3h5L16 7"/><circle cx="12" cy="13" r="3.500"/>')]
  ];
  var small = window.matchMedia && matchMedia('(max-width:700px)').matches, saved = null;
  try { saved = localStorage.getItem(KEY); } catch (e) {}
  if (saved === 'c' || (saved === null && small)) root.classList.add('sb-c');

  var path = location.pathname.replace(/index\.html$/, '');
  var nav = document.createElement('nav');
  nav.className = 'sb'; nav.setAttribute('aria-label', 'Principal');
  nav.innerHTML = '<a class="sb-brand" href="/argos/" aria-label="Argos, inicio"><i></i><span>ARGOS</span></a><ul class="sb-list"></ul>' +
    '<div class="sb-foot"><button class="sb-tog" type="button" aria-expanded="true">' + I('<path d="M15 6l-6 6 6 6"/>') + '<span class="lb">Contraer menú</span></button></div>';
  var ul = nav.querySelector('ul');
  ITEMS.forEach(function (it) {
    var li = document.createElement('li');
    if (typeof it === 'string') {
      li.className = 'sb-grp'; li.setAttribute('role', 'presentation');
      li.innerHTML = '<span class="lb">' + it + '</span><hr>';
      ul.appendChild(li); return;
    }
    var cur = it[1] === '/argos/' ? path === '/argos/' : path.indexOf(it[1]) === 0;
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
    window.dispatchEvent(new Event('resize'));
    setTimeout(function () { window.dispatchEvent(new Event('resize')); }, 250);
  });
  document.body.insertBefore(nav, document.body.firstChild);
  sync();
})();
