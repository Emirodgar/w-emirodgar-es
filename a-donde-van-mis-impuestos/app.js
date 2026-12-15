/* ¿A dónde van mis impuestos? · todo se calcula en el navegador */
(function () {
  'use strict';

  // --- Parámetros fiscales (asalariado soltero, sin hijos, menor de 65; ejercicio 2026) ---
  var P = {
    ssTrab: 0.065,          // contingencias comunes 4,70 + desempleo 1,55 + FP 0,10 + MEI 0,15
    ssEmp: 0.32,            // empresa: c. comunes 23,60 + desempleo 5,50 + FOGASA 0,20 + FP 0,60 + MEI 0,75 + AT/EP medio
    baseMax: 5101.20 * 12,  // base máxima de cotización anual
    otrosGastos: 2000,
    minPersonal: 5550,
    escala: [[12450, 0.19], [20200, 0.24], [35200, 0.30], [60000, 0.37], [300000, 0.45], [Infinity, 0.47]],
    consumo: 0.85,          // parte del sueldo neto que se consume
    indirectos: 0.12        // IVA + impuestos especiales por euro consumido (media aproximada)
  };

  var COLOR = { GF10: '--s1', GF07: '--s2', GF09: '--s3', GF04: '--s4', GF01: '--s5', GF03: '--s6', GF02: '--s7', GF08: '--s8', GF05: '--s9', GF06: '--s10' };
  var CORTO = { GF01: 'Administración general y deuda', GF06: 'Vivienda y servicios urbanos' };
  var UNID = { anio: [1, 'al año'], mes: [12, 'al mes'], dia: [365, 'al día'] };

  var D, S = { modo: 's', bruto: 25000, cuota: 6000, ss: true, iva: true, emp: false, u: 'anio' };
  var abiertos = {};
  var $ = function (id) { return document.getElementById(id); };

  // --- Formato ---
  function miles(n, dec) {
    var s = Math.abs(n).toFixed(dec || 0).split('.');
    s[0] = s[0].replace(/\B(?=(\d{3})+(?!\d))/g, '.');
    return (n < 0 ? '−' : '') + s.join(',');
  }
  function eur(n) { return miles(n, Math.abs(n) < 10 && n !== 0 ? 2 : 0) + ' €'; }
  function pct(n) { return miles(n, n < 1 ? 1 : 0) + ' %'; }
  function css(v) { return getComputedStyle($('gp')).getPropertyValue(v).trim(); }
  function leeNum(s) { var n = parseFloat(String(s).replace(/\./g, '').replace(',', '.').replace(/[^\d.]/g, '')); return isFinite(n) ? n : 0; }

  // --- Impuestos estimados ---
  function tramos(base) {
    var c = 0, prev = 0;
    for (var i = 0; i < P.escala.length && base > prev; i++) {
      c += (Math.min(base, P.escala[i][0]) - prev) * P.escala[i][1];
      prev = P.escala[i][0];
    }
    return c;
  }
  function estima(bruto) {
    var ss = Math.min(bruto, P.baseMax) * P.ssTrab;
    var rn = bruto - ss;
    var red = rn <= 14852 ? 7302 : rn <= 17673.52 ? 7302 - 1.75 * (rn - 14852) : rn <= 19747.5 ? 2364.34 - 1.14 * (rn - 17673.52) : 0;
    var base = Math.max(0, rn - P.otrosGastos - Math.max(0, red));
    var cuota = Math.max(0, tramos(base) - tramos(Math.min(base, P.minPersonal)));
    var ded = bruto <= 16576 ? 340 : bruto <= 18276 ? 340 - 0.2 * (bruto - 16576) : 0;
    var irpf = Math.max(0, cuota - ded);
    var neto = bruto - ss - irpf;
    return {
      irpf: irpf, ss: ss, neto: neto,
      iva: Math.max(0, neto) * P.consumo * P.indirectos,
      emp: Math.min(bruto, P.baseMax) * P.ssEmp
    };
  }
  function totalAnual() {
    if (S.modo === 'c') return S.cuota;
    var e = estima(S.bruto);
    return e.irpf + (S.ss ? e.ss : 0) + (S.iva ? e.iva : 0) + (S.emp ? e.emp : 0);
  }

  // --- Estado en la URL ---
  function leeURL() {
    var q = new URLSearchParams(location.search);
    if (q.get('m') === 'c') S.modo = 'c';
    if (q.has('b')) S.bruto = Math.max(0, leeNum(q.get('b')));
    if (q.has('c')) S.cuota = Math.max(0, leeNum(q.get('c')));
    if (q.get('ss') === '0') S.ss = false;
    if (q.get('iva') === '0') S.iva = false;
    if (q.get('emp') === '1') S.emp = true;
    if (UNID[q.get('u')]) S.u = q.get('u');
  }
  function urlEstado(abs) {
    var q = new URLSearchParams();
    if (S.modo === 'c') { q.set('m', 'c'); q.set('c', Math.round(S.cuota)); }
    else {
      q.set('b', Math.round(S.bruto));
      if (!S.ss) q.set('ss', '0');
      if (!S.iva) q.set('iva', '0');
      if (S.emp) q.set('emp', '1');
    }
    if (S.u !== 'anio') q.set('u', S.u);
    if (/[?&]embed=1/.test(location.search) && !abs) q.set('embed', '1');
    var base = abs ? 'https://emirodgar.es/a-donde-van-mis-impuestos/' : location.pathname;
    return base + '?' + q.toString();
  }

  // --- Pintado ---
  function pintaDesglose() {
    var e = estima(S.bruto);
    var filas = [
      ['IRPF', e.irpf, true],
      ['Cotizaciones a la Seguridad Social', e.ss, S.ss],
      ['IVA e impuestos especiales <small>(estim.)</small>', e.iva, S.iva],
      ['Cotización de la empresa', e.emp, S.emp]
    ];
    var tipo = S.bruto > 0 ? (e.irpf / S.bruto * 100) : 0;
    $('desglose').innerHTML = filas.map(function (f) {
      return '<tr' + (f[2] ? '' : ' class="is-off"') + '><td>' + f[0] + '</td><td>' + eur(f[1]) + '</td></tr>';
    }).join('') + '<tr class="im-sum"><td>Total al año <small>· IRPF efectivo ' + pct(tipo) + '</small></td><td>' + eur(totalAnual()) + '</td></tr>';
  }

  function pinta() {
    var t = totalAnual(), div = UNID[S.u][0], tot = D.total_mio;
    var tu = t / div;
    $('total').innerHTML = eur(tu) + '<small>' + UNID[S.u][1] + '</small>';
    if (S.modo === 's') pintaDesglose();

    $('bar').innerHTML = D.funciones.map(function (f) {
      return '<i style="flex-grow:' + f.mio + ';background:' + css(COLOR[f.id]) + '" title="' + f.nombre + ' · ' + pct(f.mio / tot * 100) + '"></i>';
    }).join('');

    $('lista').innerHTML = D.funciones.map(function (f) {
      var abierto = !!abiertos[f.id];
      var sub = f.sub.map(function (s) {
        return '<li><span>' + s.nombre + '</span><b>' + eur(tu * s.mio / tot) + '</b><span class="mini"><i style="width:' + (s.mio / f.mio * 100).toFixed(1) + '%;background:' + css(COLOR[f.id]) + '"></i></span></li>';
      }).join('');
      return '<li><button type="button" class="im-row" data-f="' + f.id + '" aria-expanded="' + abierto + '">' +
        '<span class="dot" style="background:' + css(COLOR[f.id]) + '"></span><span class="nm">' + (CORTO[f.id] || f.nombre) + '</span>' +
        '<span class="pc">' + pct(f.mio / tot * 100) + '</span><span class="eu">' + eur(tu * f.mio / tot) + '</span></button>' +
        '<ul class="im-sub"' + (abierto ? '' : ' hidden') + '>' + sub + '</ul></li>';
    }).join('');

    pintaTiles(tu);
    pintaContexto(t);
    pintaShare(t);
    history.replaceState(null, '', urlEstado(false));
  }

  function sub(id) {
    var f = D.funciones.filter(function (x) { return x.id === id.slice(0, 4); })[0];
    if (!f) return 0;
    if (id.length === 4) return f.mio;
    var s = f.sub.filter(function (x) { return x.id === id; })[0];
    return s ? s.mio : 0;
  }

  function pintaTiles(tu) {
    var tot = D.total_mio;
    var T = [
      ['GF1002', 'Pensiones de jubilación', 'La partida más grande de todo el gasto público.', '--s1'],
      ['GF0107', 'Intereses de la deuda', 'Lo que cuesta la deuda acumulada, sin devolver nada de ella.', '--s5'],
      ['GF0703', 'Hospitales', 'Atención hospitalaria del sistema público de salud.', '--s2'],
      [['GF0901', 'GF0902'], 'Colegios e institutos', 'Educación infantil, primaria y secundaria.', '--s3'],
      ['GF1005', 'Prestaciones por desempleo', 'Paro y subsidios.', '--s1'],
      ['GF0301', 'Policía', 'Policía Nacional, Guardia Civil y policías autonómicas y locales.', '--s6'],
      ['GF02', 'Defensa', 'Fuerzas Armadas, misiones en el exterior e I+D militar.', '--s7'],
      ['GF0803', 'Radio y televisión públicas', 'Incluye también ayudas a editoriales y medios.', '--s8']
    ];
    $('tiles').innerHTML = T.map(function (x) {
      var ids = [].concat(x[0]);
      var m = ids.reduce(function (a, id) { return a + sub(id); }, 0);
      return '<div class="im-tile" style="--c:' + css(x[3]) + '"><p class="im-tile__v">' + eur(tu * m / tot) + '<small>' + UNID[S.u][1] + '</small></p>' +
        '<p class="im-tile__l">' + x[1] + '</p><p class="im-tile__n">' + x[2] + ' ' + pct(m / tot * 100) + ' del gasto, ' + miles(m / 1000, 1) + ' mil millones de euros en ' + D.anio + '.</p></div>';
    }).join('');
  }

  function pintaContexto(t) {
    var gasto = D.gasto_mio || D.total_mio, ingr = D.ingresos_mio, def = -(D.deficit_mio || 0);
    var hab = D.poblacion_miles * 1000;
    var pc = gasto * 1e6 / hab;
    var deuda = ingr ? t * def / ingr : 0;
    var cubre = pc ? t / pc * 100 : 0;
    $('kpis').innerHTML =
      '<div class="gp-kpi"><p class="gp-kpi__l">Gasto público por habitante</p><p class="gp-kpi__v">' + eur(pc) + '</p><p class="gp-kpi__n">Todas las administraciones, ' + D.anio + '</p></div>' +
      '<div class="gp-kpi"><p class="gp-kpi__l">Gasto financiado con deuda</p><p class="gp-kpi__v">' + pct(def / gasto * 100) + '</p><p class="gp-kpi__n">' + miles(def / 1000, 1) + ' mil millones de déficit</p></div>' +
      '<div class="gp-kpi"><p class="gp-kpi__l">Deuda que acompaña a tu aportación anual</p><p class="gp-kpi__v">' + eur(deuda) + '</p><p class="gp-kpi__n">Si el déficit se repartiera como los ingresos</p></div>';
    $('ctxText').textContent = t > 0
      ? 'Con ' + eur(t) + ' al año cubres el ' + pct(cubre) + ' de lo que las administraciones gastan de media por cada habitante. Por cada 100 € que recaudan, gastan ' + miles(gasto / ingr * 100, 0) + ' €: los ' + miles(gasto / ingr * 100 - 100, 0) + ' € de diferencia se piden prestados y se pagan después con intereses.'
      : '';
  }

  function textoShare(t) {
    var tot = D.total_mio, f = D.funciones;
    var jub = sub('GF1002'), int = sub('GF0107');
    var verbo = S.modo === 's' ? 'Con un sueldo de ' + eur(S.bruto) + ', de mis ' + eur(t) + ' de impuestos' : 'De mis ' + eur(t) + ' de impuestos';
    return verbo + ' al año, ' + eur(t * f[0].mio / tot) + ' van a ' + f[0].nombre.toLowerCase() + ' (' + eur(t * jub / tot) + ' a pensiones de jubilación), ' +
      eur(t * f[1].mio / tot) + ' a ' + f[1].nombre.toLowerCase() + ' y ' + eur(t * int / tot) + ' a pagar intereses de la deuda. ¿Y los tuyos?';
  }

  function pintaShare(t) {
    var txt = textoShare(t), url = urlEstado(true);
    $('shareText').textContent = txt;
    var e = encodeURIComponent;
    $('bWa').href = 'https://wa.me/?text=' + e(txt + ' ' + url);
    $('bX').href = 'https://x.com/intent/post?text=' + e(txt) + '&url=' + e(url);
    $('bIn').href = 'https://www.linkedin.com/sharing/share-offsite/?url=' + e(url);
  }

  function copia(texto, btn, ok) {
    var fin = function () { var o = btn.textContent; btn.textContent = ok; btn.classList.add('is-ok'); setTimeout(function () { btn.textContent = o; btn.classList.remove('is-ok'); }, 1800); };
    if (navigator.clipboard) navigator.clipboard.writeText(texto).then(fin, function () { prompt('Copia el enlace:', texto); });
    else prompt('Copia el enlace:', texto);
  }

  // --- Imagen para compartir (1200×630) ---
  function imagen() {
    var t = totalAnual(), tot = D.total_mio, W = 1200, H = 630;
    var c = document.createElement('canvas'); c.width = W; c.height = H;
    var g = c.getContext('2d');
    var F = function (w, s) { return w + ' ' + s + 'px Inter, system-ui, sans-serif'; };
    g.fillStyle = '#16171a'; g.fillRect(0, 0, W, H);
    g.fillStyle = '#e0775c'; g.font = F(600, 20); g.fillText('¿A DÓNDE VAN MIS IMPUESTOS?', 60, 72);
    g.fillStyle = '#ffffff'; g.font = F(700, 56); g.fillText(eur(t) + ' al año', 60, 140);
    g.fillStyle = '#a4a7ad'; g.font = F(400, 22);
    g.fillText(S.modo === 's' ? 'Impuestos estimados con un sueldo bruto de ' + eur(S.bruto) : 'Mis impuestos anuales', 60, 178);
    var x = 60, bw = W - 120;
    D.funciones.forEach(function (f) {
      var w = bw * f.mio / tot;
      g.fillStyle = css(COLOR[f.id]); g.fillRect(x, 210, Math.max(1, w - 2), 34); x += w;
    });
    var top = D.funciones.slice(0, 8);
    top.forEach(function (f, i) {
      var col = i < 4 ? 0 : 1, row = i % 4, X = 60 + col * 560, Y = 300 + row * 64;
      g.fillStyle = css(COLOR[f.id]); g.fillRect(X, Y - 16, 16, 16);
      g.fillStyle = '#efefef'; g.font = F(500, 24); g.fillText(CORTO[f.id] || f.nombre, X + 28, Y);
      g.font = F(700, 26); g.textAlign = 'right'; g.fillText(eur(t * f.mio / tot), X + 520, Y); g.textAlign = 'left';
      g.fillStyle = '#7c8087'; g.font = F(400, 16); g.fillText(pct(f.mio / tot * 100) + ' del gasto público', X + 28, Y + 22);
    });
    g.fillStyle = '#7c8087'; g.font = F(400, 18);
    g.fillText('Gasto de las administraciones públicas españolas en ' + D.anio + ' (Eurostat, COFOG)', 60, H - 40);
    g.fillStyle = '#efefef'; g.font = F(600, 20); g.textAlign = 'right'; g.fillText('emirodgar.es/a-donde-van-mis-impuestos', W - 60, H - 40);
    var a = document.createElement('a');
    a.download = 'mis-impuestos.png'; a.href = c.toDataURL('image/png'); a.click();
  }

  // --- Controles ---
  function sincroniza() {
    $('fSueldo').hidden = S.modo !== 's';
    $('fCuota').hidden = S.modo !== 'c';
    document.querySelectorAll('.im-modo button').forEach(function (b) { b.setAttribute('aria-pressed', b.dataset.modo === S.modo); });
    document.querySelectorAll('.im-unid button').forEach(function (b) { b.setAttribute('aria-pressed', b.dataset.u === S.u); });
    $('bruto').value = miles(S.bruto); $('brutoR').value = Math.min(S.bruto, 150000);
    $('cuota').value = miles(S.cuota); $('cuotaR').value = Math.min(S.cuota, 60000);
    $('cSS').checked = S.ss; $('cIVA').checked = S.iva; $('cEmp').checked = S.emp;
  }

  function enlaza(num, rango, clave) {
    num.addEventListener('input', function () {
      S[clave] = Math.min(10000000, leeNum(num.value));
      rango.value = S[clave]; pinta();
    });
    num.addEventListener('blur', function () { num.value = miles(S[clave]); });
    num.addEventListener('focus', function () { num.select(); });
    rango.addEventListener('input', function () { S[clave] = +rango.value; num.value = miles(S[clave]); pinta(); });
  }

  function init() {
    leeURL();
    sincroniza();
    enlaza($('bruto'), $('brutoR'), 'bruto');
    enlaza($('cuota'), $('cuotaR'), 'cuota');
    document.querySelectorAll('.im-modo button').forEach(function (b) {
      b.addEventListener('click', function () {
        if (b.dataset.modo === 'c' && S.modo === 's') S.cuota = Math.round(totalAnual() / 100) * 100;
        S.modo = b.dataset.modo; sincroniza(); pinta();
      });
    });
    document.querySelectorAll('.im-unid button').forEach(function (b) {
      b.addEventListener('click', function () { S.u = b.dataset.u; sincroniza(); pinta(); });
    });
    [['cSS', 'ss'], ['cIVA', 'iva'], ['cEmp', 'emp']].forEach(function (p) {
      $(p[0]).addEventListener('change', function () { S[p[1]] = $(p[0]).checked; pinta(); });
    });
    $('lista').addEventListener('click', function (ev) {
      var b = ev.target.closest('.im-row'); if (!b) return;
      abiertos[b.dataset.f] = !abiertos[b.dataset.f];
      b.setAttribute('aria-expanded', abiertos[b.dataset.f]);
      b.nextElementSibling.hidden = !abiertos[b.dataset.f];
    });
    $('bCopy').addEventListener('click', function () { copia(urlEstado(true), this, '¡Enlace copiado!'); });
    $('bImg').addEventListener('click', imagen);
    if (navigator.share) {
      $('bShare').hidden = false;
      $('bShare').addEventListener('click', function () {
        navigator.share({ title: '¿A dónde van mis impuestos?', text: textoShare(totalAnual()), url: urlEstado(true) }).catch(function () {});
      });
    }
    var code = '<iframe src="https://emirodgar.es/a-donde-van-mis-impuestos/?embed=1" title="¿A dónde van mis impuestos?" width="100%" height="900" style="border:0;max-width:1100px" loading="lazy"></iframe>\n' +
      '<p><a href="https://emirodgar.es/a-donde-van-mis-impuestos/">Calculadora: ¿A dónde van mis impuestos?</a>, de emirodgar.es</p>';
    $('embedCode').value = code;
    $('bEmbed').addEventListener('click', function () { copia(code, this, '¡Código copiado!'); });
    // Repintar al cambiar de tema (los colores salen de las variables CSS)
    new MutationObserver(function () { if (D) pinta(); }).observe(document.documentElement, { attributes: true, attributeFilter: ['dark'] });

    fetch('/a-donde-van-mis-impuestos/data.json').then(function (r) { return r.json(); }).then(function (d) {
      D = d;
      $('updated').textContent = 'Reparto del gasto de ' + d.anio + ', último año publicado por Eurostat · datos revisados el ' + d.generado.split('-').reverse().join('/');
      $('fuentes').innerHTML = d.fuentes.map(function (f) {
        return '<li><a href="' + f.url + '" target="_blank" rel="noopener">' + f.nombre + '</a>' + (f.actualizado ? ' <span>· actualizado el ' + f.actualizado.split('-').reverse().join('/') + '</span>' : '') + '</li>';
      }).join('') + '<li>Agencia Tributaria · Ley del IRPF (escala general, reducción por rendimientos del trabajo y mínimo personal)</li><li>Seguridad Social · Bases y tipos de cotización 2026</li>';
      pinta();
    }).catch(function (e) {
      $('err').hidden = false; $('err').textContent = 'No se han podido cargar los datos. Recarga la página.';
      console.error(e);
    });
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
