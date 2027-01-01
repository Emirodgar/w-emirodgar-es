/* Brújula · Empleo público y salarios (datos reales): paneles /brujula/funcionarios/, /brujula/smi/, /brujula/trabajadores/, /brujula/inmigracion/, /brujula/vivienda/, /brujula/energia/, /brujula/economia-sumergida/, /brujula/pensiones/, /brujula/presupuestos/, /brujula/ayudas/, /brujula/sindicatos/, /brujula/educacion/, /brujula/territorios/, /brujula/mapa-sedes/, /brujula/comparativas/ y series de largo plazo de la portada */
(function () {
  var $ = function (s) { return document.querySelector(s); };
  var COL = { acc: '#f5b942', blue: '#60a5fa', ok: '#34d399', bad: '#f87171', mut: '#8e9ab3', line: '#1c2740' };
  function n(v, d) { return v == null ? '–' : Number(v).toLocaleString('es-ES', { minimumFractionDigits: d || 0, maximumFractionDigits: d || 0 }); }
  function sg(v, d) { return (v > 0 ? '+' : '') + n(v, d); }
  function cls(v) { return v > 0 ? 'up' : v < 0 ? 'dn' : 'fl'; }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function get(u) { return fetch(u).then(function (r) { if (!r.ok) throw new Error(u + ' ' + r.status); return r.json(); }); }
  function fecha(iso) { return new Date(iso).toLocaleDateString('es-ES', { day: 'numeric', month: 'long', year: 'numeric' }); }
  var charts = {};
  function chart(id, cfg) {
    if (charts[id]) charts[id].destroy();
    cfg.options = Object.assign({ maintainAspectRatio: false }, cfg.options || {});
    charts[id] = new Chart($('#' + id), cfg); return charts[id];
  }
  function kpis(list) { $('#kpis').innerHTML = list.map(function (k) { return '<div class="kpi"><span>' + esc(k[0]) + '</span><b>' + esc(k[1]) + '</b><small>' + esc(k[2] || '') + '</small></div>'; }).join(''); }
  function tabs(id, labels, onSel) {
    var t = $('#' + id); t.innerHTML = '';
    labels.forEach(function (l, i) {
      var b = document.createElement('button'); b.type = 'button'; b.textContent = l[1]; b.setAttribute('aria-pressed', i ? 'false' : 'true');
      b.onclick = function () { t.querySelectorAll('button').forEach(function (x) { x.setAttribute('aria-pressed', 'false'); }); b.setAttribute('aria-pressed', 'true'); onSel(l[0]); };
      t.appendChild(b);
    });
    onSel(labels[0][0]);
  }

  /* ---- Bandas de color según el partido del presidente del Gobierno a mitad de año ---- */
  var GOB = [];
  function gobEn(a) { var t = a + .5; for (var i = 0; i < GOB.length; i++) if (t >= GOB[i].desde && t < GOB[i].hasta) return GOB[i]; return null; }
  function gobTxt(a) { var g = gobEn(a); return g ? g.partido + ' · ' + g.presidente : '–'; }
  var bandas = { id: 'bandas', beforeDatasetsDraw: function (ch) {
    var x = ch.scales.x, a = ch.chartArea, ctx = ch.ctx, lb = ch.data.labels; if (lb.length < 2) return;
    var w = (x.getPixelForValue(1) - x.getPixelForValue(0)) / 2;
    ctx.save();
    lb.forEach(function (l, i) {
      var g = gobEn(parseInt(l, 10)); if (!g) return;
      var c = x.getPixelForValue(i), x0 = Math.max(a.left, c - w), x1 = Math.min(a.right, c + w);
      ctx.fillStyle = g.color; ctx.globalAlpha = .14; ctx.fillRect(x0, a.top, x1 - x0, a.bottom - a.top);
    });
    ctx.restore();
  } };
  /* Líneas verticales en los años con ruptura de serie */
  var rupt = { id: 'rupt', afterDatasetsDraw: function (ch) {
    var r = ch.options.plugins.rupt; if (!r || !r.anios) return;
    var x = ch.scales.x, a = ch.chartArea, ctx = ch.ctx, lb = ch.data.labels.map(String);
    ctx.save(); ctx.strokeStyle = '#e2e8f0'; ctx.globalAlpha = .55; ctx.setLineDash([4, 4]); ctx.fillStyle = '#cbd5e1'; ctx.font = '10px Inter, sans-serif';
    r.anios.forEach(function (y) {
      var i = lb.indexOf(String(y)); if (i < 1) return;
      var px = (x.getPixelForValue(i) + x.getPixelForValue(i - 1)) / 2;
      ctx.beginPath(); ctx.moveTo(px, a.top); ctx.lineTo(px, a.bottom); ctx.stroke(); ctx.fillText(r.texto || 'cambio de método', px + 3, a.top + 10);
    });
    ctx.restore();
  } };
  function chartG(id, cfg) {
    cfg.plugins = [bandas, rupt];
    var o = cfg.options = cfg.options || {}; o.plugins = o.plugins || {};
    o.plugins.tooltip = Object.assign({ callbacks: {} }, o.plugins.tooltip);
    o.plugins.tooltip.callbacks.footer = function (it) { return it.length ? 'Gobierno: ' + gobTxt(parseInt(it[0].label, 10)) : ''; };
    return chart(id, cfg);
  }
  function leyendaGob(id, desde, hasta, nota) {
    $('#' + id).innerHTML = GOB.filter(function (g) { return g.hasta > desde + .5 && g.desde < hasta + .5; }).map(function (g) {
      return '<span class="chip"><i style="background:' + g.color + '"></i>' + esc(g.partido) + ' · ' + esc(g.presidente) + ' (' + Math.floor(Math.max(g.desde, desde)) + '–' + (g.hasta >= 2100 ? 'hoy' : Math.floor(g.hasta)) + ')</span>';
    }).join('') + '<span class="chipn">El fondo indica el partido del presidente del Gobierno a mitad de cada año. No implica que la cifra dependa solo de quién gobernaba: ' + nota + '</span>';
  }
  function base() { Chart.defaults.color = COL.mut; Chart.defaults.font.family = 'Inter, system-ui, sans-serif'; Chart.defaults.borderColor = COL.line; }
  var leyenda = { position: 'bottom', labels: { boxWidth: 10, font: { size: 11 } } };

  /* ================= Empleo público ================= */
  function funcionarios(F) {
    GOB = F.gobiernos; base();
    var E = F.efectivos, C = F.categorias, U = E[E.length - 1], P = E[E.length - 2], A0 = E[0], K = F.coste, Kl = K[K.length - 1];
    $('#fecha').textContent = 'Datos a 1 de enero de ' + U.anio + ' · actualizado ' + fecha(F.generado);
    var mayor = C.slice().sort(function (a, b) { return U[b.id] - U[a.id]; })[0];
    var carrera = F.ultimo.tipo_personal.filter(function (t) { return t.tipo === 'Funcionarios de carrera'; })[0].n;
    kpis([['Empleados públicos', n(U.total / 1e6, 2) + ' M', sg(U.total - P.total) + ' frente a enero de ' + P.anio],
          ['Funcionarios de carrera', n(carrera / U.total * 100, 1) + ' %', n(carrera) + ' personas; el resto, interinos y laborales'],
          ['Colectivo más numeroso', mayor.nombre, n(U[mayor.id]) + ' (' + n(U[mayor.id] / U.total * 100, 1) + ' %)'],
          ['Coste de personal ' + Kl.anio, n(Kl.total / 1000, 1) + ' mil M€', n(Kl.pct_pib, 1) + ' % del PIB · sueldos y cotizaciones']]);
    var anios = E.map(function (e) { return e.anio; }), rup = F.rupturas.map(function (r) { return r.anio; });
    tabs('modo', [['n', 'Efectivos'], ['pct', 'Variación desde ' + A0.anio], ['apil', 'Apilado']], function (m) {
      var apil = m === 'apil';
      chartG('evo', { type: apil ? 'bar' : 'line', data: { labels: anios, datasets: C.map(function (c) {
        return { label: c.nombre, data: E.map(function (e) { return m === 'pct' ? (e[c.id] / A0[c.id] - 1) * 100 : e[c.id]; }), borderColor: c.color, backgroundColor: c.color, tension: .25, pointRadius: 2, borderWidth: 2 };
      }) }, options: { interaction: { mode: 'index', intersect: false }, plugins: { legend: leyenda, rupt: { anios: rup },
        tooltip: { callbacks: { label: function (c) { return c.dataset.label + ': ' + (m === 'pct' ? sg(c.parsed.y, 1) + ' %' : n(c.parsed.y)); } } } },
        scales: { x: { stacked: apil }, y: { stacked: apil, ticks: { callback: function (v) { return m === 'pct' ? v + ' %' : n(v / 1000) + ' mil'; } } } } } });
    });
    var NE = 'buena parte del empleo público lo gestionan comunidades autónomas y ayuntamientos.';
    leyendaGob('gob-evo', A0.anio, U.anio, NE);
    $('#rupturas').innerHTML = F.rupturas.map(function (r) { return '<b>' + r.anio + ':</b> ' + esc(r.texto); }).join(' ');

    chart('reparto', { type: 'doughnut', data: { labels: C.map(function (c) { return c.nombre; }), datasets: [{ data: C.map(function (c) { return U[c.id]; }), backgroundColor: C.map(function (c) { return c.color; }), borderColor: '#0d1322' }] },
      options: { plugins: { legend: { position: 'right', labels: { boxWidth: 10, font: { size: 11 } } }, tooltip: { callbacks: { label: function (c) { return c.label + ': ' + n(c.parsed) + ' (' + n(c.parsed / U.total * 100, 1) + ' %)'; } } } } } });

    $('#tcat').innerHTML = C.slice().sort(function (a, b) { return U[b.id] - U[a.id]; }).map(function (c) {
      var v = U[c.id] - A0[c.id];
      return '<tr><td style="white-space:normal;min-width:260px"><span class="chip" style="padding:1px 7px"><i style="background:' + c.color + '"></i>' + esc(c.nombre) + '</span><small style="display:block;color:var(--mut);font-size:11.5px;margin-top:3px;line-height:1.35">' + esc(c.incluye) + '</small></td><td>' + n(U[c.id]) + '</td><td>' + n(A0[c.id]) + '</td><td class="' + cls(v) + '">' + sg(v) + '</td><td class="' + cls(v) + '">' + sg(v / A0[c.id] * 100, 1) + ' %</td></tr>';
    }).join('');
    $('#ttipo').innerHTML = F.ultimo.tipo_personal.map(function (t) { return '<tr><td>' + esc(t.tipo) + '</td><td>' + n(t.n) + '</td><td>' + n(t.n / U.total * 100, 1) + ' %</td></tr>'; }).join('');
    $('#tdet').innerHTML = F.ultimo.detalle.map(function (d) { return '<tr><td>' + esc(d.grupo) + '</td><td style="text-align:left;white-space:normal">' + esc(d.parte) + '</td><td>' + n(d.n) + '</td></tr>'; }).join('');

    var KF = F.coste_funciones, K2 = K.filter(function (k) { return k.anio >= 2004; });
    chartG('coste', { data: { labels: K2.map(function (k) { return k.anio; }), datasets: KF.map(function (f) {
      return { type: 'bar', label: f.nombre, data: K2.map(function (k) { return k[f.id] / 1000; }), backgroundColor: f.color, stack: 'c', yAxisID: 'y', order: 2 };
    }).concat([{ type: 'line', label: '% del PIB (eje derecho)', data: K2.map(function (k) { return k.pct_pib; }), borderColor: '#e2e8f0', backgroundColor: '#e2e8f0', borderDash: [5, 4], pointRadius: 1.5, tension: .25, yAxisID: 'y1', order: 1 }]) },
      options: { interaction: { mode: 'index', intersect: false }, plugins: { legend: leyenda,
        tooltip: { callbacks: { label: function (c) { return c.dataset.yAxisID === 'y1' ? 'Coste total: ' + n(c.parsed.y, 1) + ' % del PIB' : c.dataset.label + ': ' + n(c.parsed.y, 1) + ' mil M€'; } } } },
        scales: { x: { stacked: true }, y: { stacked: true, title: { display: true, text: 'miles de millones de €' } }, y1: { position: 'right', min: 8, grid: { drawOnChartArea: false }, ticks: { callback: function (v) { return v + ' %'; } } } } } });
    leyendaGob('gob-coste', 2004, Kl.anio, NE);
    var k0 = K2[0];
    $('#tcoste').innerHTML = KF.map(function (f) { return '<tr><td>' + esc(f.nombre) + '</td><td>' + n(Kl[f.id]) + '</td><td>' + n(Kl[f.id] / Kl.total * 100, 1) + ' %</td><td>' + n(k0[f.id]) + '</td><td class="up">' + sg((Kl[f.id] / k0[f.id] - 1) * 100, 0) + ' %</td></tr>'; }).join('') +
      '<tr><td><b>Total</b></td><td><b>' + n(Kl.total) + '</b></td><td>100 %</td><td>' + n(k0.total) + '</td><td class="up">' + sg((Kl.total / k0.total - 1) * 100, 0) + ' %</td></tr>';
    $('#hcoste').textContent = 'Millones de € · ' + Kl.anio + ' vs ' + k0.anio;
  }

  /* ================= SMI y salarios ================= */
  function salarios(S) {
    GOB = S.gobiernos; base();
    var Z = S.serie, ult = function (k) { return Z.filter(function (z) { return z[k] != null; }).slice(-1)[0]; };
    var hoy = new Date().getFullYear(), sA = Z.filter(function (z) { return z.anio === hoy; })[0] || ult('smi_mes'), sN = Z.filter(function (z) { return z.anio === sA.anio + 1; })[0], sP = Z.filter(function (z) { return z.anio === sA.anio - 1; })[0], m = ult('media');
    $('#fecha').textContent = 'Actualizado ' + fecha(S.generado);
    kpis([['SMI ' + sA.anio, n(sA.smi_mes) + ' €/mes', n(sA.smi_anual) + ' € al año en 14 pagas · ' + sg((sA.smi_mes / sP.smi_mes - 1) * 100, 1) + ' %'],
          sN ? ['SMI ' + sN.anio + ' (aprobado)', n(sN.smi_mes) + ' €/mes', sg((sN.smi_mes / sA.smi_mes - 1) * 100, 1) + ' % · ' + n(sN.smi_anual) + ' €/año'] : null,
          ['Salario medio ' + m.anio, n(m.media) + ' €/año', 'Mediana: ' + n(m.mediana) + ' € · INE'],
          ['SMI / salario mediano', n(m.smi_pct_mediana, 1) + ' %', m.anio + ' · ' + n(m.smi_pct_media, 1) + ' % del salario medio']].filter(Boolean));

    // Índice de precios (IPCA) con base en el último año con salario: para pasar a euros constantes
    var base_ = m.anio, idx = {}; idx[base_] = 1;
    for (var i = Z.length - 1; i >= 0; i--) { var z = Z[i]; if (z.anio < base_ && Z[i + 1].ipca != null && idx[z.anio + 1] != null) idx[z.anio] = idx[z.anio + 1] / (1 + Z[i + 1].ipca / 100); }
    for (i = 0; i < Z.length; i++) { z = Z[i]; if (z.anio > base_ && z.ipca != null && idx[z.anio - 1] != null) idx[z.anio] = idx[z.anio - 1] * (1 + z.ipca / 100); }
    var anios = Z.map(function (z) { return z.anio; });
    tabs('modo', [['nom', 'Euros de cada año'], ['real', 'Euros de ' + base_ + ' (sin inflación)']], function (md) {
      var f = function (z, k) { if (z[k] == null) return null; if (md === 'nom') return z[k]; return idx[z.anio] ? z[k] / idx[z.anio] : null; };
      chartG('evo', { type: 'line', data: { labels: anios, datasets: [
        { label: 'Salario medio', data: Z.map(function (z) { return f(z, 'media'); }), borderColor: COL.blue, backgroundColor: COL.blue, tension: .25, pointRadius: 2, borderWidth: 2.5 },
        { label: 'Salario mediano (la mitad cobra menos)', data: Z.map(function (z) { return f(z, 'mediana'); }), borderColor: COL.ok, backgroundColor: COL.ok, borderDash: [6, 4], tension: .25, pointRadius: 2, borderWidth: 2 },
        { label: 'Salario mínimo (SMI, 14 pagas)', data: Z.map(function (z) { return f(z, 'smi_anual'); }), borderColor: COL.acc, backgroundColor: COL.acc, stepped: 'middle', pointRadius: 2, borderWidth: 2.5 }] },
        options: { interaction: { mode: 'index', intersect: false }, plugins: { legend: leyenda, tooltip: { callbacks: { label: function (c) { return c.dataset.label + ': ' + n(c.parsed.y) + ' €/año'; } } } },
          scales: { y: { min: 0, title: { display: true, text: md === 'nom' ? '€ brutos al año' : '€ brutos al año, a precios de ' + base_ }, ticks: { callback: function (v) { return n(v / 1000) + ' mil'; } } } } } });
    });
    var NS = 'el SMI lo fija el Gobierno, pero los salarios dependen sobre todo del ciclo económico y de la negociación colectiva.';
    leyendaGob('gob-evo', Z[0].anio, Z[Z.length - 1].anio, NS);

    var R = Z.filter(function (z) { return z.smi_pct_media != null; });
    chartG('ratio', { type: 'line', data: { labels: R.map(function (z) { return z.anio; }), datasets: [
      { label: 'SMI como % del salario mediano', data: R.map(function (z) { return z.smi_pct_mediana; }), borderColor: COL.ok, backgroundColor: COL.ok, tension: .25, pointRadius: 2 },
      { label: 'SMI como % del salario medio', data: R.map(function (z) { return z.smi_pct_media; }), borderColor: COL.blue, backgroundColor: COL.blue, tension: .25, pointRadius: 2 }] },
      options: { interaction: { mode: 'index', intersect: false }, plugins: { legend: leyenda, tooltip: { callbacks: { label: function (c) { return c.dataset.label + ': ' + n(c.parsed.y, 1) + ' %'; } } } },
        scales: { y: { min: 0, max: 80, ticks: { callback: function (v) { return v + ' %'; } } } } } });
    leyendaGob('gob-ratio', R[0].anio, R[R.length - 1].anio, NS);

    var EU = S.europa.paises;
    chart('europa', { type: 'bar', data: { labels: EU.map(function (p) { return p.pais; }), datasets: [{ label: '€/mes (12 pagas)', data: EU.map(function (p) { return p.eur_mes_12; }), backgroundColor: EU.map(function (p) { return p.codigo === 'ES' ? COL.acc : '#33456b'; }) }] },
      options: { indexAxis: 'y', plugins: { legend: { display: false }, tooltip: { callbacks: { label: function (c) { return n(c.parsed.x) + ' €/mes en 12 pagas'; } } } }, scales: { y: { ticks: { autoSkip: false, font: { size: 11 } } } } } });
    $('#heu').textContent = 'Eurostat · ' + S.europa.periodo.replace('-S2', ' (julio)').replace('-S1', ' (enero)');

    $('#historico').innerHTML = Z.slice().reverse().map(function (z, i, a) {
      var prev = a[i + 1], v = prev ? (z.smi_mes / prev.smi_mes - 1) * 100 : null;
      return '<tr><td>' + z.anio + (z.nota ? ' <span class="pill" title="' + esc(z.nota) + '">nota</span>' : '') + '</td><td>' + n(z.smi_mes, 2) + ' €</td><td>' + n(z.smi_anual) + ' €</td><td class="' + cls(v) + '">' + (v == null ? '–' : sg(v, 1) + ' %') + '</td><td>' + (z.ipca == null ? '–' : n(z.ipca, 1) + ' %') + '</td><td>' + (z.media ? n(z.media) + ' €' : '–') + '</td><td>' + (z.mediana ? n(z.mediana) + ' €' : '–') + '</td><td>' + (z.smi_pct_mediana ? n(z.smi_pct_mediana, 1) + ' %' : '–') + '</td><td>' + esc(gobTxt(z.anio)) + '</td></tr>';
    }).join('');
  }

  /* ================= Trabajadores ================= */
  function trabajadores(T) {
    GOB = T.gobiernos; base();
    var n = function (v, d) { return Number(v).toLocaleString('es-ES', { minimumFractionDigits: d || 0, maximumFractionDigits: d || 0, useGrouping: 'always' }); };
    var sg = function (v, d) { return (v > 0 ? '+' : '') + n(v, d); };
    var MES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'];
    var mesT = function (m) { return MES[+m.slice(5) - 1] + ' de ' + m.slice(0, 4); }, trim = function (t) { return t.slice(5) + '.º trimestre de ' + t.slice(0, 4); };
    var A = T.afiliacion, S = A.serie, P = T.paro.serie, E = T.epa.serie, u = S[S.length - 1], p = P[P.length - 1], e = E[E.length - 1], e1 = E[E.length - 5];
    var hace = function (s, k) { var m = (+s[s.length - 1][0].slice(0, 4) - k) + s[s.length - 1][0].slice(4); return s.filter(function (x) { return x[0] === m; })[0]; };
    var a1 = hace(S, 1), a10 = hace(S, 10), p1 = hace(P, 1), mx = S.reduce(function (a, b) { return b[1] > a[1] ? b : a; });
    var v = function (a, b) { return (a / b - 1) * 100; };
    $('#fecha').textContent = 'Afiliación: ' + mesT(u[0]) + ' · paro: ' + mesT(p[0]) + ' · EPA: ' + trim(e[0]);
    kpis([['Afiliados a la Seguridad Social', n(u[1] / 1e6, 2) + ' M', sg(u[1] - a1[1]) + ' en un año (' + sg(v(u[1], a1[1]), 1) + ' %)'],
          ['Autónomos', n(u[3] / 1e6, 2) + ' M', n(u[3] / u[1] * 100, 1) + ' % de los afiliados · ' + sg(u[3] - a1[3]) + ' en un año'],
          ['Máximo de afiliados', n(mx[1] / 1e6, 2) + ' M', mesT(mx[0])],
          ['Paro registrado', n(p[1] / 1e6, 2) + ' M', sg(p[1] - p1[1]) + ' en un año (' + sg(v(p[1], p1[1]), 1) + ' %)'],
          ['Tasa de paro (EPA)', n(e[3], 2) + ' %', sg(e[3] - e1[3], 2) + ' puntos en un año · ' + trim(e[0])],
          ['Temporalidad (EPA)', n(e[4], 1) + ' %', 'de los asalariados tiene contrato temporal']]);

    var REG = [[2, 'Régimen General', COL.blue], [3, 'Autónomos', COL.acc], [4, 'Asalariados del campo', COL.ok], [5, 'Empleadas de hogar', '#f472b6'], [6, 'Mar y carbón', COL.mut]];
    var mm = u[0].slice(5), Y = S.filter(function (x) { return x[0].slice(5) === mm; }), an = Y.map(function (x) { return x[0].slice(0, 4); });
    $('#hevo').textContent = '(' + MES[+mm - 1] + ' de cada año)';
    tabs('modo', [['n', 'Afiliados'], ['pct', '% del total'], ['idx', 'Variación desde ' + an[0]]], function (m) {
      var linea = m === 'idx';
      chartG('evo', { type: linea ? 'line' : 'bar', data: { labels: an, datasets: REG.map(function (r) {
        return { label: r[1], data: Y.map(function (x) { return m === 'n' ? x[r[0]] / 1e6 : m === 'pct' ? x[r[0]] / x[1] * 100 : v(x[r[0]], Y[0][r[0]]); }), backgroundColor: r[2], borderColor: r[2], borderWidth: linea ? 2 : 0, pointRadius: linea ? 2 : 0, tension: .25 };
      }) }, options: { interaction: { mode: 'index', intersect: false }, plugins: { legend: leyenda, tooltip: { callbacks: { label: function (c) { return c.dataset.label + ': ' + (m === 'n' ? n(Y[c.dataIndex][REG[c.datasetIndex][0]]) : linea ? sg(c.parsed.y, 1) + ' %' : n(c.parsed.y, 1) + ' %'); } } } },
        scales: { x: { stacked: !linea }, y: { stacked: !linea, max: m === 'pct' ? 100 : undefined, ticks: { callback: function (x) { return m === 'n' ? n(x) + ' M' : n(x) + ' %'; } } } } } });
    });
    leyendaGob('gob-evo', +an[0], +an[an.length - 1], 'el empleo depende sobre todo del ciclo económico.');
    var celda = function (x, t) { return '<td class="' + cls(x) + '">' + t + '</td>'; };
    $('#regimenes').innerHTML = REG.concat([[1, 'Total']]).map(function (r) {
      var k = r[0], b = k === 1 ? ['<b>', '</b>'] : ['', ''];
      return '<tr><td>' + b[0] + r[1] + b[1] + '</td><td>' + b[0] + n(u[k]) + b[1] + '</td><td>' + n(u[k] / u[1] * 100, 1) + ' %</td>' + celda(u[k] - a1[k], sg(u[k] - a1[k])) + celda(u[k] - a1[k], sg(v(u[k], a1[k]), 1) + ' %') + celda(u[k] - a10[k], sg(v(u[k], a10[k]), 1) + ' %') + '</tr>';
    }).join('');
    chart('edad', { type: 'bar', data: { labels: A.edad.map(function (x) { return x[0]; }), datasets: [{ label: 'Hombres', data: A.edad.map(function (x) { return x[1]; }), backgroundColor: COL.blue }, { label: 'Mujeres', data: A.edad.map(function (x) { return x[2]; }), backgroundColor: COL.acc }] },
      options: { interaction: { mode: 'index', intersect: false }, plugins: { legend: leyenda, tooltip: { callbacks: { label: function (c) { return c.dataset.label + ': ' + n(c.parsed.y); } } } }, scales: { x: { grid: { display: false } }, y: { ticks: { callback: function (x) { return n(x / 1e6, 1) + ' M'; } } } } } });

    tabs('serie', [['a', 'Afiliados'], ['t', 'Autónomos'], ['p', 'Paro registrado']], function (k) {
      var s = k === 'p' ? P : S, i = k === 't' ? 3 : 1, c = k === 'p' ? COL.bad : k === 't' ? COL.acc : COL.blue, q = s.reduce(function (a, b) { return b[i] > a[i] ? b : a; }), z = s.reduce(function (a, b) { return b[i] < a[i] ? b : a; });
      chart('mes', { type: 'line', data: { labels: s.map(function (x) { return x[0]; }), datasets: [{ data: s.map(function (x) { return x[i] / 1e6; }), borderColor: c, backgroundColor: c, borderWidth: 2, pointRadius: 0, pointHoverRadius: 4 }] },
        options: { interaction: { mode: 'index', intersect: false }, plugins: { legend: { display: false }, tooltip: { callbacks: { title: function (t) { return mesT(t[0].label); }, label: function (t) { return n(s[t.dataIndex][i]) + ' personas'; } } } },
          scales: { x: { grid: { display: false }, ticks: { maxTicksLimit: 10, maxRotation: 0, callback: function (x) { return this.getLabelForValue(x).slice(0, 4); } } }, y: { ticks: { callback: function (x) { return n(x, 1) + ' M'; } } } } } });
      $('#mesn').textContent = 'Máximo: ' + n(q[i]) + ' en ' + mesT(q[0]) + '. Mínimo: ' + n(z[i]) + ' en ' + mesT(z[0]) + '. Datos sin ajuste estacional: la afiliación suele bajar y el paro suele subir cada enero.';
    });

    var X = A.sectores.filter(function (x) { return x[1] >= 1e4; });
    chart('sector', { type: 'bar', data: { labels: X.map(function (x) { return x[0]; }), datasets: [{ label: 'Régimen General', data: X.map(function (x) { return x[1] - x[2]; }), backgroundColor: COL.blue }, { label: 'Autónomos', data: X.map(function (x) { return x[2]; }), backgroundColor: COL.acc }] },
      options: { indexAxis: 'y', interaction: { mode: 'index', axis: 'y', intersect: false }, plugins: { legend: leyenda, tooltip: { callbacks: { label: function (c) { return c.dataset.label + ': ' + n(c.parsed.x); }, footer: function (t) { return 'Total: ' + n(X[t[0].dataIndex][1]); } } } },
        scales: { x: { stacked: true, ticks: { callback: function (x) { return n(x / 1e6, 1) + ' M'; } } }, y: { stacked: true, grid: { display: false }, ticks: { autoSkip: false, font: { size: 11 } } } } } });
    $('#ccaa').innerHTML = A.ccaa.map(function (c) { var d = v(c.t, c.hace1); return '<tr><td>' + esc(c.n) + '</td><td>' + n(c.t) + '</td>' + celda(d, sg(d, 1) + ' %') + '<td>' + n(c.aut / c.t * 100, 1) + ' %</td></tr>'; }).join('');

    chart('epa', { type: 'line', data: { labels: E.map(function (x) { return x[0]; }), datasets: [[2, 'Tasa de empleo (16 años o más)', COL.ok], [4, 'Temporalidad (% de asalariados)', COL.acc], [3, 'Tasa de paro', COL.bad]].map(function (r) { return { label: r[1], data: E.map(function (x) { return x[r[0]]; }), borderColor: r[2], backgroundColor: r[2], borderWidth: 2, pointRadius: 0, pointHoverRadius: 4 }; }) },
      options: { interaction: { mode: 'index', intersect: false }, plugins: { legend: leyenda, tooltip: { callbacks: { title: function (t) { return trim(t[0].label); }, label: function (c) { return c.dataset.label + ': ' + n(c.parsed.y, 2) + ' %'; } } } },
        scales: { x: { grid: { display: false }, ticks: { maxTicksLimit: 9, maxRotation: 0, callback: function (x) { return this.getLabelForValue(x).slice(0, 4); } } }, y: { min: 0, ticks: { callback: function (x) { return x + ' %'; } } } } } });
    var fp = function (l, suf) { return l.map(function (x) { return '<tr><td>' + esc((x[0] + (suf || '')).replace(' o más años', ' años o más')) + '</td><td>' + n(x[1]) + '</td><td>' + n(x[1] / p[1] * 100, 1) + ' %</td></tr>'; }).join(''); };
    $('#paro').innerHTML = fp([['Hombres', p[2]], ['Mujeres', p[3]]]) + fp(T.paro.edad, ' años') + fp(T.paro.sectores);
  }

  /* Mapa por comunidades, compartido por varios paneles: el color va del azul oscuro al ámbar según el valor.
     met = { clave: [título, función(comunidad), unidad] }; extra(comunidad) añade líneas al globo; un cuarto valor en met fija los decimales; onClic(nombre) al pulsar */
  function mapaCcaa(geo, ccaa, met, extra, onClic) {
    var por = {}; ccaa.forEach(function (c) { por[c.n] = c; }); por['Illes Balears'] = por.Baleares; por['Principado de Asturias'] = por.Asturias;
    var map = L.map('mapa', { attributionControl: false, zoomSnap: .25, minZoom: 4.5, scrollWheelZoom: false }), capa = null;
    L.rectangle(geo.canarias_caja, { color: '#2a3858', weight: 1, fill: false, dashArray: '4 4', interactive: false }).addTo(map);
    tabs('metrica', Object.keys(met).map(function (k) { return [k, met[k][0]]; }), function (k) {
      var g = met[k][1], vals = ccaa.map(g).filter(function (x) { return x != null; }), lo = Math.min.apply(null, vals), hi = Math.max.apply(null, vals);
      if (capa) capa.remove();
      capa = L.geoJSON(geo, { style: function (x) { var y = g(por[x.properties.ccaa]), t = (y - lo) / (hi - lo), z = function (a, b) { return Math.round(a + (b - a) * t); }; return { fillColor: y == null ? '#111827' : 'rgb(' + z(30, 245) + ',' + z(44, 185) + ',' + z(76, 66) + ')', fillOpacity: 1, color: '#0d1322', weight: .6 }; },
        onEachFeature: function (x, l) { var c = por[x.properties.ccaa], y = g(c); l.bindTooltip('<b>' + esc(c.n) + '</b><br>' + met[k][0] + ': ' + (y == null ? 'sin datos' : n(y, met[k][3] === undefined ? 1 : met[k][3]) + met[k][2]) + (extra ? '<br>' + extra(c) : ''), { sticky: true, className: 'tip' }); if (onClic) l.on('click', function () { onClic(c.n); }); } }).addTo(map);
    });
    var ajusta = function () { map.invalidateSize(); map.fitBounds(capa.getBounds(), { padding: [10, 10] }); };
    ajusta(); setTimeout(ajusta, 200); window.addEventListener('resize', ajusta);
  }

  /* ================= Inmigración ================= */
  function inmigracion(I, geo) {
    GOB = I.gobiernos; base();
    var n = function (v, d) { return v == null ? '–' : Number(v).toLocaleString('es-ES', { minimumFractionDigits: d || 0, maximumFractionDigits: d || 0, useGrouping: 'always' }); };
    var sg = function (v, d) { return (v > 0 ? '+' : '') + n(v, d); };
    var MES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'];
    var mesT = function (m) { return MES[+m.slice(5) - 1] + ' de ' + m.slice(0, 4); }, trim = function (t) { return t.slice(5) + '.º trimestre de ' + t.slice(0, 4); };
    var P = I.poblacion, S = P.serie, O = P.origen, A = I.afiliacion, F = A.serie, E = I.epa.serie, u = S[S.length - 1], u1 = S[S.length - 2], f = F[F.length - 1], f1 = F[F.length - 13], e = E[E.length - 1];
    var v = function (a, b) { return (a / b - 1) * 100; }, pc = function (a, b) { return n(a / b * 100, 1) + ' %'; };
    var celda = function (x) { return '<td class="' + cls(x) + '">' + sg(x, 1) + ' %</td>'; };
    $('#fecha').textContent = 'Población: 1 de enero de ' + u[0] + ' · afiliación: ' + mesT(f[0]) + ' · EPA: ' + trim(e[0]);
    kpis([['Nacionalidad extranjera', n(u[2] / 1e6, 2) + ' M', pc(u[2], u[1]) + ' de la población · ' + sg(u[2] - u1[2]) + ' en un año'],
          ['Nacidos en el extranjero', n(u[3] / 1e6, 2) + ' M', pc(u[3], u[1]) + ' de la población'],
          ['Nacidos fuera, con nacionalidad española', n(u[4] / 1e6, 2) + ' M', pc(u[4], u[3]) + ' de los nacidos en el extranjero'],
          ['Afiliados extranjeros', n(f[1] / 1e6, 2) + ' M', pc(f[1], A.total) + ' de los afiliados · ' + sg(f[1] - f1[1]) + ' en un año'],
          ['Tasa de paro de extranjeros', n(e[2], 1) + ' %', 'Españoles: ' + n(e[1], 1) + ' % · ' + trim(e[0])]]);

    var CO = [COL.blue, COL.mut, '#fb923c', COL.ok, COL.acc, '#a78bfa'], an = S.map(function (x) { return x[0]; });
    tabs('modo', [['n', 'Personas'], ['pob', '% de la población'], ['ext', '% de los extranjeros']], function (m) {
      chartG('evo', { type: 'line', data: { labels: an, datasets: P.origenes.map(function (o, i) {
        return { label: o, data: O.map(function (x, j) { return m === 'n' ? x[i + 1] / 1e6 : x[i + 1] / S[j][m === 'pob' ? 1 : 2] * 100; }), borderColor: CO[i], backgroundColor: CO[i] + '99', fill: true, borderWidth: 1.5, pointRadius: 0, pointHoverRadius: 4, tension: .2 };
      }) }, options: { interaction: { mode: 'index', intersect: false }, plugins: { legend: leyenda, rupt: { anios: [P.ruptura_ue], texto: 'Brexit' }, tooltip: { callbacks: { label: function (c) { return c.dataset.label + ': ' + (m === 'n' ? n(O[c.dataIndex][c.datasetIndex + 1]) : n(c.parsed.y, 1) + ' %'); } } } },
        scales: { x: { grid: { display: false } }, y: { stacked: true, min: 0, max: m === 'ext' ? 100 : undefined, ticks: { callback: function (x) { return m === 'n' ? n(x) + ' M' : n(x) + ' %'; } } } } } });
    });
    leyendaGob('gob-evo', an[0], an[an.length - 1], 'las migraciones dependen también de la economía y de la situación en los países de origen.');
    $('#ruptura').textContent = 'Desde ' + P.ruptura_ue + ' el Reino Unido deja de contar en la Unión Europea y pasa a «Resto de Europa»: el salto de ese año entre los dos grupos se debe a eso.';
    chart('nacidos', { type: 'line', data: { labels: an, datasets: [[3, 'Nacidos en el extranjero', COL.acc], [2, 'Nacionalidad extranjera', COL.blue], [4, 'Nacidos fuera, con nacionalidad española', COL.ok]].map(function (r) { return { label: r[1], data: S.map(function (x) { return x[r[0]] / 1e6; }), borderColor: r[2], backgroundColor: r[2], borderWidth: 2, pointRadius: 0, pointHoverRadius: 4, idx: r[0] }; }) },
      options: { interaction: { mode: 'index', intersect: false }, plugins: { legend: leyenda, tooltip: { callbacks: { label: function (c) { return c.dataset.label + ': ' + n(S[c.dataIndex][c.dataset.idx]); } } } }, scales: { x: { grid: { display: false } }, y: { min: 0, ticks: { callback: function (x) { return n(x) + ' M'; } } } } } });
    chart('afi', { type: 'bar', data: { labels: F.map(function (x) { return x[0]; }), datasets: [[3, 'Resto del mundo', COL.acc], [2, 'Unión Europea', COL.blue]].map(function (r) { return { label: r[1], data: F.map(function (x) { return x[r[0]] / 1e6; }), backgroundColor: r[2], idx: r[0] }; }) },
      options: { interaction: { mode: 'index', intersect: false }, plugins: { legend: leyenda, tooltip: { callbacks: { title: function (t) { return mesT(t[0].label); }, label: function (c) { return c.dataset.label + ': ' + n(F[c.dataIndex][c.dataset.idx]); }, footer: function (t) { return 'Total: ' + n(F[t[0].dataIndex][1]); } } } },
        scales: { x: { stacked: true, grid: { display: false }, ticks: { maxRotation: 0, autoSkip: false, callback: function (x) { var l = this.getLabelForValue(x); return l.slice(5) === '01' ? l.slice(0, 4) : null; } } }, y: { stacked: true, ticks: { callback: function (x) { return n(x, 1) + ' M'; } } } } } });
    var R = I.regularizacion;
    $('#afin').innerHTML = 'Parte de la subida de 2026 viene del proceso extraordinario de regularización: el ' + fecha(R.fecha) + ' había ' + n(R.afiliados) + ' afiliados relacionados con él, según el <a href="' + esc(R.url) + '" style="color:var(--acc)">Ministerio de Inclusión</a>.';

    $('#paises').innerHTML = I.paises.map(function (p) { return '<tr><td>' + esc(p.n) + '</td><td>' + n(p.pob) + '</td><td>' + pc(p.pob, u[2]) + '</td>' + celda(v(p.pob, p.pob_hace1)) + '<td>' + n(p.afi) + '</td>' + (p.afi ? celda(v(p.afi, p.afi_hace1)) : '<td>–</td>') + '</tr>'; }).join('');
    $('#ccaa').innerHTML = I.ccaa.map(function (c) { return '<tr><td>' + esc(c.n) + '</td><td>' + n(c.ext) + '</td><td>' + pc(c.ext, c.pob) + '</td><td>' + pc(c.nacidos, c.pob) + '</td><td>' + esc(c.origen) + '</td><td>' + n(c.afi) + '</td><td>' + pc(c.afi, c.afi_total) + '</td></tr>'; }).join('');
    $('#regimenes').innerHTML = A.regimenes.map(function (r) { return '<tr><td>' + esc(r[0]) + '</td><td>' + n(r[2]) + '</td><td>' + pc(r[2], r[1]) + '</td></tr>'; }).join('') + '<tr><td><b>Total</b></td><td><b>' + n(f[1]) + '</b></td><td>' + pc(f[1], A.total) + '</td></tr>';

    var X = A.sectores.slice().sort(function (a, b) { return b[2] - a[2]; }), med = f[1] / A.total * 100;
    chart('sector', { type: 'bar', data: { labels: X.map(function (x) { return x[0]; }), datasets: [{ data: X.map(function (x) { return x[2]; }), backgroundColor: X.map(function (x) { return x[2] >= med ? COL.acc : '#33456b'; }) }] },
      options: { indexAxis: 'y', plugins: { legend: { display: false }, tooltip: { callbacks: { label: function (c) { return n(c.parsed.x, 1) + ' % de los afiliados del sector (' + n(X[c.dataIndex][1]) + ')'; } } } }, scales: { x: { ticks: { callback: function (x) { return x + ' %'; } } }, y: { grid: { display: false }, ticks: { autoSkip: false, font: { size: 11 } } } } } });
    chart('paro', { type: 'line', data: { labels: E.map(function (x) { return x[0]; }), datasets: [[1, 'Españoles', COL.acc], [3, 'Extranjeros de la UE', COL.blue], [4, 'Extranjeros de fuera de la UE', COL.bad]].map(function (r) { return { label: r[1], data: E.map(function (x) { return x[r[0]]; }), borderColor: r[2], backgroundColor: r[2], borderWidth: 2, pointRadius: 0, pointHoverRadius: 4 }; }) },
      options: { interaction: { mode: 'index', intersect: false }, plugins: { legend: leyenda, tooltip: { callbacks: { title: function (t) { return trim(t[0].label); }, label: function (c) { return c.dataset.label + ': ' + n(c.parsed.y, 1) + ' %'; } } } },
        scales: { x: { grid: { display: false }, ticks: { maxTicksLimit: 12, maxRotation: 0, callback: function (x) { return this.getLabelForValue(x).slice(0, 4); } } }, y: { min: 0, ticks: { callback: function (x) { return x + ' %'; } } } } } });

    mapaCcaa(geo, I.ccaa, { ext: ['% de población extranjera', function (c) { return c.ext / c.pob * 100; }, ' %'], nac: ['% de nacidos fuera', function (c) { return c.nacidos / c.pob * 100; }, ' %'], afi: ['% de los afiliados', function (c) { return c.afi / c.afi_total * 100; }, ' %'] },
      function (c) { return 'Origen principal: ' + esc(c.origen); });
  }

  /* ================= Vivienda ================= */
  function vivienda(V, geo) {
    GOB = V.gobiernos; base();
    var n = function (v, d) { return v == null ? '–' : Number(v).toLocaleString('es-ES', { minimumFractionDigits: d || 0, maximumFractionDigits: d || 0, useGrouping: 'always' }); };
    var sg = function (v, d) { return (v > 0 ? '+' : '') + n(v, d); };
    var MES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'];
    var mesT = function (m) { return MES[+m.slice(5) - 1] + ' de ' + m.slice(0, 4); }, trim = function (t) { return t.slice(5) + '.º trimestre de ' + t.slice(0, 4); };
    var ult = function (s, k) { return s[s.length - 1 - (k || 0)]; }, v = function (a, b) { return (a / b - 1) * 100; };
    var P = V.precio.serie, I = V.ipv.serie, C = V.compraventas.serie, H = V.hipotecas.serie, N = V.iniciadas.serie, T = V.tenencia.serie, A = V.alquiler;
    var p = ult(P), i = ult(I), c = ult(C), c1 = ult(C, 12), h = ult(H), h1 = ult(H, 12), o = ult(N), o1 = ult(N, 12);
    var anual = function (s) { return { grid: { display: false }, ticks: { autoSkip: false, maxRotation: 0, callback: function (x) { var l = this.getLabelForValue(x), a = +l.slice(0, 4); return /(T1|-01)$/.test(l) && a % (this.width / (s.length / (l.length > 6 ? 12 : 4)) < 34 ? 5 : 2) === 0 ? a : null; } } }; };
    var eje = function (u, d) { return { ticks: { callback: function (x) { return n(x, d) + u; } } }; };
    $('#fecha').textContent = 'Precio: ' + trim(p[0]) + ' · índice: ' + trim(i[0]) + ' · ventas: ' + mesT(c[0]);
    kpis([['Precio de la vivienda libre', n(p[1]) + ' €/m²', sg(v(p[1], ult(P, 4)[1]), 1) + ' % en un año · ' + trim(p[0])],
          ['Índice de precios del INE', sg(i[1], 1) + ' %', 'en un año · ' + trim(i[0])],
          ['Precio en años de renta', n(p[2], 1) + ' años', 'de ingresos brutos de un hogar · hace un año, ' + n(ult(P, 4)[2], 1)],
          ['Compraventas', n(c[1] + c[2]), sg(v(c[1] + c[2], c1[1] + c1[2]), 1) + ' % · 12 meses hasta ' + mesT(c[0])],
          ['Viviendas iniciadas', n(o[1] + o[2]), sg(v(o[1] + o[2], o1[1] + o1[2]), 1) + ' % · 12 meses hasta ' + mesT(o[0])],
          ['Alquiler (IPC)', sg(A.ipc[1], 1) + ' %', 'en un año · ' + mesT(A.ipc[0])]]);

    var MODO = { m2: [1, '€/m²', 0, 'Precio medio de tasación de la vivienda libre, sin descontar la inflación.'],
                 renta: [2, 'años', 1, 'Años de ingresos brutos completos que un hogar mediano necesitaría para pagar una vivienda media.'],
                 esf: [3, '%', 1, 'Parte de la renta anual disponible de un hogar mediano que se llevaría la hipoteca durante el primer año, con un préstamo por el 80 % del precio. Depende del precio y también de los tipos de interés.'] };
    tabs('modo', [['m2', '€ por m²'], ['renta', 'Años de renta'], ['esf', '% de la renta']], function (k) {
      var M = MODO[k];
      chartG('precio', { type: 'line', data: { labels: P.map(function (x) { return x[0]; }), datasets: [{ data: P.map(function (x) { return x[M[0]]; }), borderColor: COL.acc, backgroundColor: COL.acc, borderWidth: 2.5, pointRadius: 0, pointHoverRadius: 4 }] },
        options: { interaction: { mode: 'index', intersect: false }, plugins: { legend: { display: false }, tooltip: { callbacks: { title: function (t) { return trim(t[0].label); }, label: function (x) { return n(x.parsed.y, M[2]) + ' ' + M[1]; } } } }, scales: { x: anual(P), y: Object.assign({ min: 0 }, eje(' ' + M[1])) } } });
      $('#modon').textContent = M[3];
    });
    leyendaGob('gob-precio', +P[0][0].slice(0, 4), +p[0].slice(0, 4), 'los precios dependen también de los tipos de interés, los salarios y las viviendas que se construyen.');

    var linea = function (r, s) { return { label: r[1], data: s.map(function (x) { return x[r[0]]; }), borderColor: r[2], backgroundColor: r[2], borderWidth: 2, pointRadius: 0, pointHoverRadius: 4 }; };
    var barra = function (r, s) { return { label: r[1], data: s.map(function (x) { return x[r[0]]; }), borderColor: r[2], backgroundColor: r[2] + '99', fill: true, borderWidth: 1.5, pointRadius: 0, pointHoverRadius: 4 }; };
    var pct = function (x) { return x.dataset.label + ': ' + n(x.parsed.y, 1) + ' %'; };
    chart('ipv', { type: 'line', data: { labels: I.map(function (x) { return x[0]; }), datasets: [[2, 'Nueva', COL.blue], [3, 'Segunda mano', COL.acc]].map(function (r) { return linea(r, I); }) },
      options: { interaction: { mode: 'index', intersect: false }, plugins: { legend: leyenda, tooltip: { callbacks: { title: function (t) { return trim(t[0].label); }, label: pct, footer: function (t) { return 'Total: ' + n(I[t[0].dataIndex][1], 1) + ' %'; } } } }, scales: { x: anual(I), y: eje(' %') } } });
    var E = V.paises.datos; $('#paisf').textContent = '(' + trim(V.paises.fecha) + ')';
    chart('paises', { type: 'bar', data: { labels: E.map(function (x) { return x[0]; }), datasets: [{ data: E.map(function (x) { return x[1]; }), backgroundColor: E.map(function (x) { return x[0] === 'España' ? COL.acc : '#33456b'; }) }] },
      options: { indexAxis: 'y', plugins: { legend: { display: false }, tooltip: { callbacks: { label: function (x) { return sg(x.parsed.x, 1) + ' %'; } } } }, scales: { x: eje(' %'), y: { grid: { display: false } } } } });
    var apilado = function (id, s, r) {
      chart(id, { type: 'line', data: { labels: s.map(function (x) { return x[0]; }), datasets: r.map(function (q) { return barra(q, s); }) },
        options: { interaction: { mode: 'index', intersect: false }, plugins: { legend: leyenda, tooltip: { callbacks: { title: function (t) { return '12 meses hasta ' + mesT(t[0].label); }, label: function (x) { return x.dataset.label + ': ' + n(x.parsed.y); }, footer: function (t) { var x = s[t[0].dataIndex]; return 'Total: ' + n(x[1] + x[2]); } } } },
          scales: { x: anual(s), y: { stacked: true, min: 0, ticks: { callback: function (x) { return n(x / 1000) + ' mil'; } } } } } });
    };
    apilado('ventas', C, [[2, 'Usada', COL.acc], [1, 'Nueva', COL.blue]]);
    apilado('iniciadas', N, [[1, 'Libres', COL.acc], [2, 'Protegidas', COL.ok]]);
    chart('hipotecas', { type: 'line', data: { labels: H.map(function (x) { return x[0]; }), datasets: [Object.assign(barra([1, 'Hipotecas en 12 meses', COL.blue], H), { yAxisID: 'y' }), Object.assign(linea([2, 'Tipo de interés', COL.acc], H), { yAxisID: 'y1' })] },
      options: { interaction: { mode: 'index', intersect: false }, plugins: { legend: leyenda, tooltip: { callbacks: { title: function (t) { return mesT(t[0].label); }, label: function (x) { return x.dataset.label + ': ' + (x.datasetIndex ? n(x.parsed.y, 2) + ' %' : n(x.parsed.y)); } } } },
        scales: { x: anual(H), y: { min: 0, ticks: { callback: function (x) { return n(x / 1000) + ' mil'; } } }, y1: Object.assign({ position: 'right', min: 0, grid: { drawOnChartArea: false } }, eje(' %')) } } });
    chart('tenencia', { type: 'line', data: { labels: T.map(function (x) { return x[0]; }), datasets: [[1, 'Propiedad', COL.acc], [2, 'Alquiler', COL.blue], [3, 'Cedida', COL.mut]].map(function (r) { return linea(r, T); }) },
      options: { interaction: { mode: 'index', intersect: false }, plugins: { legend: leyenda, tooltip: { callbacks: { label: pct } } }, scales: { x: { grid: { display: false }, ticks: { maxTicksLimit: 9, maxRotation: 0 } }, y: Object.assign({ min: 0, max: 100 }, eje(' %')) } } });

    $('#alqa').textContent = A.anio;
    var pc = function (x) { return x == null ? 'sin datos' : sg(x, 1) + ' %'; };
    var filaC = function (x, b) { return '<tr' + (b ? ' style="font-weight:700"' : '') + '><td>' + esc(x.n) + '</td><td>' + pc(x.ipv) + '</td><td>' + pc(x.ipv_acum) + '</td><td>' + pc(x.alquiler) + '</td><td>' + n(x.ventas) + '</td><td>' + n(x.ventas_mil, 1) + '</td><td>' + n(x.hipoteca) + ' €</td></tr>'; };
    var hab = V.ccaa.reduce(function (s, x) { return s + x.ventas / x.ventas_mil; }, 0);
    $('#ccaa').innerHTML = filaC({ n: 'España', ipv: i[1], ipv_acum: V.ipv.acumulado, alquiler: A.acumulado, ventas: c[1] + c[2], ventas_mil: (c[1] + c[2]) / hab, hipoteca: V.hipotecas.importe_medio }, true) +
      V.ccaa.slice().sort(function (a, b) { return b.ipv - a.ipv; }).map(function (x) { return filaC(x); }).join('');
    $('#zonas').innerHTML = V.precio.zonas.concat([['España', p[1], ult(P, 4)[1]]]).map(function (z) { return '<tr><td>' + esc(z[0]) + '</td><td>' + n(z[1]) + '</td><td>' + pc(v(z[1], z[2])) + '</td></tr>'; }).join('');
    mapaCcaa(geo, V.ccaa, { ipv: ['Precio, en 1 año', function (x) { return x.ipv; }, ' %'], acum: ['Precio, desde 2015', function (x) { return x.ipv_acum; }, ' %'], alq: ['Alquiler, 2015-' + A.anio, function (x) { return x.alquiler; }, ' %'], ven: ['Ventas por 1.000 hab.', function (x) { return x.ventas_mil; }, ''] });
  }

  /* ================= Energía ================= */
  function energia(D) {
    GOB = D.gobiernos; base();
    var n = function (v, d) { return v == null ? '–' : Number(v).toLocaleString('es-ES', { minimumFractionDigits: d || 0, maximumFractionDigits: d || 0, useGrouping: 'always' }); };
    var sg = function (v, d) { return (v > 0 ? '+' : '') + n(v, d); };
    var MES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'];
    var mesT = function (m) { return MES[+m.slice(5) - 1] + ' de ' + m.slice(0, 4); }, sem = function (s) { return s.slice(-1) + '.º semestre de ' + s.slice(0, 4); };
    var ult = function (s, k) { return s[s.length - 1 - (k || 0)]; }, v = function (a, b) { return (a / b - 1) * 100; }, suma = function (x) { return x.reduce(function (a, b) { return a + b; }, 0); };
    var S = D.electricidad.serie, G = D.electricidad.campos.slice(1), NR = D.electricidad.renovables, M = D.mayorista.serie;
    // Suma de 12 meses: quita la estacionalidad del viento, el sol y la lluvia
    var A = S.slice(11).map(function (x, i) { var w = S.slice(i, i + 12); return [x[0]].concat(x.slice(1).map(function (_, k) { return suma(w.map(function (y) { return y[k + 1]; })); })); });
    var gen = function (x) { return suma(x.slice(1, G.length + 1)); }, ren = function (x) { return suma(x.slice(1, NR + 1)) / gen(x) * 100; };
    var a = ult(A), a1 = ult(A, 12), m = ult(M), m1 = ult(M, 12), dep = ult(D.dependencia), R = D.renovables.serie, r = ult(R), luz = ult(D.hogares.luz), luz1 = ult(D.hogares.luz, 2), gas = ult(D.hogares.gas), gas1 = ult(D.hogares.gas, 2);
    var eje = function (u, d) { return { ticks: { callback: function (x) { return n(x, d) + u; } } }; };
    var ejeAnios = function (s) { return { grid: { display: false }, ticks: { autoSkip: false, maxRotation: 0, callback: function (x) { var l = this.getLabelForValue(x), y = +l.slice(0, 4); return /(-01|-S1)$/.test(l) && y % (this.width / (s.length / (/S/.test(l) ? 2 : 12)) < 34 ? 5 : 2) === 0 ? y : null; } } }; };
    var linea = function (t, d, c) { return { label: t, data: d, borderColor: c, backgroundColor: c, borderWidth: 2, pointRadius: 0, pointHoverRadius: 4 }; };
    var col = function (s, k) { return s.map(function (x) { return x[k]; }); };
    var idx = { mode: 'index', intersect: false };

    $('#fecha').textContent = 'Electricidad: ' + mesT(a[0]) + ' · precio mayorista: ' + mesT(m[0]) + ' · hogares: ' + sem(luz[0]) + ' · dependencia: ' + dep[0];
    kpis([['Electricidad renovable', n(ren(a), 1) + ' %', 'hace un año, ' + n(ren(a1), 1) + ' % · 12 meses hasta ' + mesT(a[0])],
          ['Precio mayorista de la luz', n(m[1], 1) + ' €/MWh', 'hace un año, ' + n(m1[1], 1) + ' · ' + mesT(m[0])],
          ['Luz en los hogares', n(luz[1] * 100, 1) + ' cts/kWh', sg(v(luz[1], luz1[1]), 1) + ' % en un año · UE: ' + n(luz[2] * 100, 1) + ' · hogar de 2.500 a 4.999 kWh al año'],
          ['Gas en los hogares', n(gas[1] * 100, 1) + ' cts/kWh', sg(v(gas[1], gas1[1]), 1) + ' % en un año · UE: ' + n(gas[2] * 100, 1)],
          ['Energía que viene de fuera', n(dep[1], 1) + ' %', 'Unión Europea: ' + n(dep[2], 1) + ' % · ' + dep[0]],
          ['Renovables en toda la energía', n(r[1], 1) + ' %', 'Unión Europea: ' + n(r[2], 1) + ' % · ' + r[0]]]);

    var CG = ['#34d399', '#fbbf24', '#38bdf8', '#a3e635', '#a78bfa', '#fb923c', '#f87171', '#64748b', '#94a3b8'];
    tabs('modo', [['pct', '% del total'], ['gwh', 'TWh']], function (k) {
      chart('mix', { type: 'line', data: { labels: col(A, 0), datasets: G.map(function (g, i) { return { label: g, data: A.map(function (x) { return k === 'pct' ? x[i + 1] / gen(x) * 100 : x[i + 1] / 1000; }), borderColor: CG[i], backgroundColor: CG[i] + 'b3', fill: true, borderWidth: 1, pointRadius: 0, pointHoverRadius: 3 }; }) },
        options: { interaction: idx, plugins: { legend: leyenda, tooltip: { callbacks: { title: function (t) { return '12 meses hasta ' + mesT(t[0].label) + ' · renovables: ' + n(ren(A[t[0].dataIndex]), 1) + ' %'; }, label: function (c) { return c.dataset.label + ': ' + n(c.parsed.y, 1) + (k === 'pct' ? ' %' : ' TWh'); } } } },
          scales: { x: ejeAnios(A), y: Object.assign({ stacked: true, min: 0, max: k === 'pct' ? 100 : undefined }, eje(k === 'pct' ? ' %' : ' TWh')) } } });
    });
    var a0 = A[0], pc = function (x) { return '<td class="' + cls(x) + '">' + sg(x, 1) + ' %</td>'; };
    $('#tabla0').textContent = a0[0].slice(0, 4);
    $('#fuentes').innerHTML = G.map(function (g, i) { return [g, a[i + 1], a1[i + 1], a0[i + 1]]; }).sort(function (x, y) { return y[1] - x[1]; }).map(function (x) { return '<tr><td>' + esc(x[0]) + '</td><td>' + n(x[1]) + '</td><td>' + n(x[1] / gen(a) * 100, 1) + ' %</td>' + pc(v(x[1], x[2])) + '<td>' + n(x[3] / gen(a0) * 100, 1) + ' %</td></tr>'; }).join('') +
      '<tr style="font-weight:700"><td>Total</td><td>' + n(gen(a)) + '</td><td>100 %</td>' + pc(v(gen(a), gen(a1))) + '<td>100 %</td></tr>';

    chart('mayorista', { type: 'line', data: { labels: col(M, 0), datasets: [linea('España', col(M, 1), COL.acc), linea('Alemania', col(M, 2), COL.blue), linea('Francia', col(M, 3), '#a78bfa')] },
      options: { interaction: idx, plugins: { legend: leyenda, tooltip: { callbacks: { title: function (t) { return mesT(t[0].label); }, label: function (c) { return c.dataset.label + ': ' + n(c.parsed.y, 1) + ' €/MWh'; } } } }, scales: { x: ejeAnios(M), y: Object.assign({ min: 0 }, eje(' €')) } } });
    $('#mayon').textContent = 'Media mensual del mercado diario, en €/MWh (100 €/MWh son 10 céntimos por kWh). No incluye peajes ni impuestos.';
    var HN = { luz: 'Precio con impuestos de un hogar que gasta entre 2.500 y 4.999 kWh al año.', gas: 'Precio con impuestos de un hogar que gasta entre 20 y 200 GJ al año (de 5.600 a 55.600 kWh).' };
    tabs('hog', [['luz', 'Luz'], ['gas', 'Gas']], function (k) {
      var H = D.hogares[k]; $('#hogn').textContent = HN[k];
      chart('hogares', { type: 'line', data: { labels: col(H, 0), datasets: [linea('España', H.map(function (x) { return x[1] * 100; }), COL.acc), linea('Unión Europea', H.map(function (x) { return x[2] * 100; }), COL.blue)] },
        options: { interaction: idx, plugins: { legend: leyenda, tooltip: { callbacks: { title: function (t) { return sem(t[0].label); }, label: function (c) { return c.dataset.label + ': ' + n(c.parsed.y, 1) + ' cts/kWh'; } } } }, scales: { x: ejeAnios(H), y: Object.assign({ min: 0 }, eje(' cts')) } } });
    });

    var TR = D.hogares.tramos; $('#trs').textContent = '(' + sem(TR.semestre) + ')';
    $('#tramos').innerHTML = TR.datos.map(function (x) { var d = (x[1] - x[2]) * 100; return '<tr><td>' + esc(x[0]) + '</td><td>' + n(x[1] * 100, 2) + '</td><td>' + n(x[2] * 100, 2) + '</td><td>' + sg(d, 2) + '</td></tr>'; }).join('');

    var dos = function (id, s, i, j, max, c) {
      c(id, { type: 'line', data: { labels: col(s, 0), datasets: [linea('España', col(s, i), COL.acc), linea('Unión Europea', col(s, j), COL.blue)] },
        options: { interaction: idx, plugins: { legend: leyenda, tooltip: { callbacks: { label: function (x) { return x.dataset.label + ': ' + n(x.parsed.y, 1) + ' %'; } } } }, scales: { x: { grid: { display: false }, ticks: { maxTicksLimit: 9, maxRotation: 0 } }, y: Object.assign({ min: 0, max: max }, eje(' %')) } } });
    };
    dos('dependencia', D.dependencia, 1, 2, 100, chartG);
    leyendaGob('gob-dep', D.dependencia[0][0], dep[0], 'la dependencia cambia despacio y depende también del clima, los precios y la actividad económica.');
    $('#depn').textContent = 'Parte de la energía usada que se importa, descontando lo que se exporta. Eurostat cuenta la nuclear como energía propia, aunque el uranio se importe.';
    tabs('renm', [['t', 'Toda la energía'], ['e', 'Electricidad']], function (k) { dos('renovables', R, k === 't' ? 1 : 3, k === 't' ? 2 : 4, undefined, chart); });
    $('#renn').textContent = 'Cuota sobre el consumo final según la norma europea, que suaviza los años de mucha o poca lluvia y viento. Por eso no coincide con la del primer gráfico.';

    var B = D.balance, FB = B.fuentes; $('#bala').textContent = '(' + B.anio + ')';
    chart('balance', { type: 'bar', data: { labels: col(FB, 0), datasets: [{ data: FB.map(function (x) { return x[1] / B.total * 100; }), backgroundColor: FB.map(function (x) { return x[0] === 'Renovables' ? COL.ok : x[0] === 'Nuclear' ? '#a78bfa' : '#fb923c'; }) }] },
      options: { indexAxis: 'y', plugins: { legend: { display: false }, tooltip: { callbacks: { label: function (c) { return n(c.parsed.x, 1) + ' % · ' + n(FB[c.dataIndex][1] / 1000, 1) + ' millones de toneladas equivalentes de petróleo'; } } } }, scales: { x: eje(' %'), y: { grid: { display: false } } } } });
    $('#baln').textContent = 'Incluye el combustible de coches, barcos y aviones, calefacciones e industria: la electricidad es solo una parte.';

    var U = D.gas.ultimos, Y = D.gas.serie.concat([['12 meses'].concat(U.pct)]), CP = [COL.acc, COL.blue, COL.bad, COL.ok, '#475569'];
    chart('gas', { type: 'bar', data: { labels: col(Y, 0), datasets: D.gas.campos.slice(1).map(function (p, i) { return { label: p, data: col(Y, i + 1), backgroundColor: CP[i] }; }) },
      options: { interaction: idx, plugins: { legend: leyenda, tooltip: { callbacks: { label: function (c) { return c.dataset.label + ': ' + n(c.parsed.y, 1) + ' %'; } } } }, scales: { x: { stacked: true, grid: { display: false }, ticks: { maxRotation: 0, font: { size: 10 } } }, y: Object.assign({ stacked: true, max: 100 }, eje(' %')) } } });
    $('#gasn').textContent = 'La última barra son los 12 últimos meses con datos, hasta ' + mesT(U.hasta) + (U.sin_datos.length ? '. Eurostat no tiene aún ' + U.sin_datos.map(mesT).join(' ni ') + '.' : '.');

    var E = D.emisiones.serie, e = ult(E), CE = [COL.acc, COL.blue, COL.ok, COL.bad, '#64748b'], tE = function (x) { return suma(x.slice(1, 6)); };
    chart('emisiones', { type: 'bar', data: { labels: col(E, 0), datasets: CE.map(function (c, i) { return { label: D.emisiones.campos[i + 1], data: col(E, i + 1), backgroundColor: c }; }) },
      options: { interaction: idx, plugins: { legend: leyenda, tooltip: { callbacks: { label: function (c) { return c.dataset.label + ': ' + n(c.parsed.y, 1) + ' Mt'; }, footer: function (t) { return 'Total: ' + n(tE(E[t[0].dataIndex]), 1) + ' Mt'; } } } }, scales: { x: { stacked: true, grid: { display: false }, ticks: { maxTicksLimit: 9, maxRotation: 0 } }, y: Object.assign({ stacked: true }, eje(' Mt')) } } });
    $('#emin').textContent = 'Millones de toneladas de CO₂ equivalente. En ' + e[0] + ' la energía causó el ' + n(tE(e) / e[6] * 100) + ' % de las emisiones de España.';

    var X = D.intercambios.serie, CF = [COL.blue, COL.ok, COL.acc, COL.mut];
    chart('saldos', { type: 'bar', data: { labels: col(X, 0), datasets: CF.map(function (c, i) { return { label: D.intercambios.campos[i + 1], data: X.map(function (x) { return x[i + 1] / 1000; }), backgroundColor: c }; }) },
      options: { interaction: idx, plugins: { legend: leyenda, tooltip: { callbacks: { label: function (c) { return c.dataset.label + ': ' + sg(c.parsed.y, 1) + ' TWh'; }, footer: function (t) { return 'Total: ' + sg(suma(X[t[0].dataIndex].slice(1)) / 1000, 1) + ' TWh'; } } } }, scales: { x: { stacked: true, grid: { display: false }, ticks: { maxTicksLimit: 9, maxRotation: 0 } }, y: Object.assign({ stacked: true }, eje(' TWh')) } } });
    $('#saln').textContent = 'Exportaciones menos importaciones: por encima de cero, España vende más electricidad de la que compra a ese país.';

    var P = D.paises; ['p0', 'p1'].forEach(function (i, k) { $('#' + i).textContent = '(' + P.fechas[k] + ')'; }); ['p2', 'p3'].forEach(function (i, k) { var f = P.fechas[k + 2]; $('#' + i).textContent = '(' + f.slice(-1) + 'S ' + f.slice(0, 4) + ')'; });
    $('#paises').innerHTML = P.datos.map(function (x) { return '<tr' + (x[0] === 'España' ? ' style="font-weight:700"' : '') + '><td>' + esc(x[0]) + '</td><td>' + n(x[1], 1) + ' %</td><td>' + n(x[2], 1) + ' %</td><td>' + n(x[3], 3) + '</td><td>' + n(x[4], 3) + '</td></tr>'; }).join('');
  }

  /* ================= Economía sumergida ================= */
  function sumergida(D, geo) {
    GOB = D.gobiernos; base();
    var n = function (v, d) { return v == null ? '–' : Number(v).toLocaleString('es-ES', { minimumFractionDigits: d || 0, maximumFractionDigits: d || 0, useGrouping: 'always' }); };
    var sg = function (v, d) { return (v > 0 ? '+' : '') + n(v, d); };
    var ult = function (s, k) { return s[s.length - 1 - (k || 0)]; }, v = function (a, b) { return (a / b - 1) * 100; }, col = function (s, k) { return s.map(function (x) { return x[k]; }); };
    var idx = { mode: 'index', intersect: false }, pct = { ticks: { callback: function (x) { return n(x) + ' %'; } } }, sinX = { grid: { display: false } };
    var E = D.estimaciones, of = E[0], NO = D.no_observada, I = D.iva, i = ult(I.serie), F = D.fraude.serie, f = ult(F), T = ult(D.trabajo.serie), A = D.inspeccion.aflorado, a = ult(A), S = D.inspeccion.falsos_autonomos;
    $('#fecha').textContent = 'Últimos datos: estimaciones de ' + of.anio + ' y ' + E[1].anio + ' · IVA: ' + i[0] + ' · Hacienda e Inspección: ' + f[0];
    kpis([['Economía no observada, oficial', n(of.es, 1) + ' % del PIB', 'unos ' + n(NO.meur / 1000) + '.000 M€ · UE: ' + n(of.ue, 1) + ' % · ' + of.anio],
          ['Otras estimaciones', n(E[1].es, 1) + '–' + n(E[2].es, 1) + ' %', 'del PIB, según el método · ' + E[1].anio + ' y ' + E[2].anio],
          ['IVA que no se ingresa', n(i[3]) + ' M€', n(i[1], 1) + ' % del total · UE: ' + n(i[2], 1) + ' % · ' + i[0]],
          ['Trabajo no declarado', n(T[1], 1) + ' %', 'del sector privado · UE: ' + n(T[2], 1) + ' % · ' + T[0]],
          ['Recuperado por Hacienda', n(f[1]) + ' M€', sg(v(f[1], ult(F, 1)[1]), 1) + ' % en un año · ' + f[0]],
          ['Empleos aflorados', n(a[1]), sg(v(a[1], ult(A, 1)[1]), 1) + ' % en un año · ' + a[0]]]);

    chart('estima', { type: 'bar', data: { labels: [['Oficial', '(estadística)'], ['EY', '(uso de efectivo)'], ['Schneider', '(modelo)']], datasets: [{ label: 'España', data: E.map(function (x) { return x.es; }), backgroundColor: COL.acc }, { label: 'Unión Europea', data: E.map(function (x) { return x.ue; }), backgroundColor: COL.blue }] },
      options: { interaction: idx, plugins: { legend: leyenda, tooltip: { callbacks: { title: function (t) { var x = E[t[0].dataIndex]; return x.quien + ' · ' + x.anio; }, label: function (c) { return c.dataset.label + ': ' + n(c.parsed.y, 1) + ' % del PIB'; } } } }, scales: { x: sinX, y: Object.assign({ min: 0 }, pct) } } });
    $('#estiman').textContent = 'En porcentaje del PIB. La cifra oficial ya está sumada al PIB que publica el INE. Los modelos parten de indicios, como el dinero en efectivo o el paro, y suelen dar resultados más altos.';
    chart('partes', { type: 'bar', data: { labels: NO.partes.map(function (x) { var p = x[0].split(' '), m = Math.ceil(p.length / 2); return [p.slice(0, m).join(' '), p.slice(m).join(' ')]; }), datasets: [{ data: col(NO.partes, 1), backgroundColor: [COL.acc, COL.bad, COL.mut, COL.blue] }] },
      options: { indexAxis: 'y', plugins: { legend: { display: false }, tooltip: { callbacks: { label: function (c) { return n(c.parsed.x, 1) + ' % del PIB'; } } } }, scales: { x: { ticks: { callback: function (x) { return n(x, 1) + ' %'; } } }, y: { grid: { display: false } } } } });
    $('#partesn').textContent = 'En porcentaje del PIB de ' + of.anio + '. Los sectores con más actividad oculta son ' + NO.sectores.map(function (x) { return x[0].toLowerCase() + ' (' + n(x[1], 1) + ' % de lo que produce)'; }).join(', ').replace(/, ([^,]*\([^)]*\))$/, ' y $1') + '.';

    var P = I.serie;
    chartG('iva', { type: 'line', data: { labels: col(P, 0), datasets: [[1, 'España', COL.acc], [2, 'Unión Europea', COL.blue]].map(function (r) { return { label: r[1], data: col(P, r[0]), borderColor: r[2], backgroundColor: r[2], borderWidth: 2.5, pointRadius: 2, pointHoverRadius: 4, tension: .2 }; }) },
      options: { interaction: idx, plugins: { legend: leyenda, tooltip: { callbacks: { label: function (c) { return c.dataset.label + ': ' + n(c.parsed.y, 1) + ' %' + (c.datasetIndex ? '' : ' (' + n(P[c.dataIndex][3]) + ' M€)'); } } } }, scales: { x: sinX, y: Object.assign({ min: 0 }, pct) } } });
    leyendaGob('gob-iva', P[0][0], i[0], 'influyen también las quiebras, los impagos y el ciclo económico.');
    $('#ivan').textContent = 'Parte del IVA que debería ingresarse y no llega. Incluye fraude, pero también impagos, quiebras y errores. Para ' + I.prevision[0] + ' la Comisión adelanta un ' + n(I.prevision[1], 1) + ' % en España (' + n(I.prevision[2]) + ' M€), aún como previsión.';
    var L = I.paises; $('#paisa').textContent = '(' + i[0] + ')';
    chart('paises', { type: 'bar', data: { labels: col(L, 0), datasets: [{ data: col(L, 1), backgroundColor: L.map(function (x) { return x[0] === 'España' ? COL.acc : '#33456b'; }) }] },
      options: { indexAxis: 'y', plugins: { legend: { display: false }, tooltip: { callbacks: { label: function (c) { return n(c.parsed.x, 1) + ' % del IVA debido'; } } } }, scales: { x: pct, y: { grid: { display: false }, ticks: { autoSkip: false, font: { size: 11 } } } } } });

    chartG('fraude', { type: 'bar', data: { labels: col(F, 0), datasets: [{ label: 'Resultados', data: col(F, 1), backgroundColor: COL.acc }] },
      options: { interaction: idx, plugins: { legend: { display: false }, tooltip: { callbacks: { label: function (c) { var x = F[c.dataIndex]; return n(x[1]) + ' M€' + (x[2] ? ' · ' + n(x[2], 2) + ' € por cada euro gastado' : ''); } } } }, scales: { x: sinX, y: { min: 0, ticks: { callback: function (x) { return n(x) + ' M€'; } } } } } });
    leyendaGob('gob-fraude', F[0][0], f[0], 'las devoluciones extraordinarias denegadas mueven mucho la cifra de cada año.');
    $('#frauden').textContent = 'Suma lo ingresado tras las inspecciones, las devoluciones denegadas y las declaraciones presentadas fuera de plazo. No es todo economía sumergida.';
    var MI = { a: [A, 'Empleos aflorados', 'Suma altas en la Seguridad Social, extranjeros sin permiso de trabajo y jornadas ampliadas. Depende de cuánto se inspecciona, no solo de cuánto fraude hay.'],
               f: [S, 'Falsos autónomos regularizados', 'Trabajadores que figuraban como autónomos y debían ser asalariados. Los saltos se deben sobre todo a las plataformas digitales.'] };
    tabs('itsst', [['a', 'Empleos aflorados'], ['f', 'Falsos autónomos']], function (k) {
      var X = MI[k]; $('#itssn').textContent = X[2];
      chart('itss', { type: 'bar', data: { labels: col(X[0], 0), datasets: [{ label: X[1], data: col(X[0], 1), backgroundColor: COL.blue }] }, options: { plugins: { legend: { display: false }, tooltip: { callbacks: { label: function (c) { return n(c.parsed.y) + ' personas'; } } } }, scales: { x: sinX, y: { min: 0, ticks: { callback: function (x) { return n(x); } } } } } });
    });

    var C = D.ccaa, dif = function (c) { return c.v[0] == null ? null : c.v[1] - c.v[0]; };
    $('#c0').textContent = C.anios[0]; $('#c1').textContent = C.anios[1];
    var fila = function (x, b) { return '<tr' + (b ? ' style="font-weight:700"' : '') + '><td>' + esc(x.n) + '</td><td>' + n(x.v[0], 1) + ' %</td><td>' + n(x.v[1], 1) + ' %</td><td>' + sg(dif(x), 1) + '</td></tr>'; };
    $('#ccaa').innerHTML = fila({ n: 'España', v: C.espana }, true) + C.datos.filter(function (x) { return x.v[0] != null; }).sort(function (x, y) { return y.v[1] - x.v[1]; }).map(function (x) { return fila(x); }).join('');
    $('#ccaan').textContent = 'Estimación de la Universidad de Murcia, en porcentaje del PIB de cada comunidad. No cubre Ceuta ni Melilla. 2020 fue el año de la pandemia, con el PIB hundido.';
    mapaCcaa(geo, C.datos, { b: ['% del PIB, ' + C.anios[1], function (c) { return c.v[1]; }, ' %'], a: ['% del PIB, ' + C.anios[0], function (c) { return c.v[0]; }, ' %'] });
    [['f1', D.fraude.url], ['f2', D.fraude.url_avance], ['f3', D.inspeccion.url], ['f4', D.trabajo.url], ['f5', C.url]].forEach(function (x) { $('#' + x[0]).href = x[1]; });
  }

  /* ================= Pensiones ================= */
  function pensiones(D, geo) {
    GOB = D.gobiernos; base();
    var n = function (v, d) { return v == null ? '–' : Number(v).toLocaleString('es-ES', { minimumFractionDigits: d || 0, maximumFractionDigits: d || 0, useGrouping: 'always' }); };
    var sg = function (v, d) { return (v > 0 ? '+' : '') + n(v, d); }, col = function (s, k) { return s.map(function (x) { return x[k]; }); }, ult = function (s) { return s[s.length - 1]; };
    var MESES = 'enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre'.split(' '), mes = function (m) { return MESES[m.slice(5) - 1] + ' de ' + m.slice(0, 4); };
    var idx = { mode: 'index', intersect: false }, pct = { ticks: { callback: function (x) { return n(x) + ' %'; } } }, sinX = { grid: { display: false } };
    var U = D.ultimo, H = D.hace1, var1 = function (k, i) { return (U[k][i] / H[k][i] - 1) * 100; }, R = D.ratio.serie, r = ult(R), G = D.gasto.serie, g = ult(G), F = D.fondo.serie, f = ult(F), C = D.cuentas.serie, c = ult(C), P = D.pensionistas;
    var linea = function (label, data, color, mas) { return Object.assign({ type: 'line', label: label, data: data, borderColor: color, backgroundColor: color, borderWidth: 2.5, pointRadius: 2, pointHoverRadius: 4, tension: .2 }, mas || {}); };
    $('#fecha').textContent = 'Pensiones de ' + mes(D.fecha) + ' · Cuentas: ' + c[0] + ' · Gasto europeo: ' + g[0];
    kpis([['Nómina mensual', n(U.imp[5] / 1000) + ' M€', sg(var1('imp', 5), 1) + ' % en un año · ' + mes(D.fecha)],
          ['Pensiones', n(U.num[5]), 'las cobran ' + n(P.total) + ' personas'],
          ['Jubilación media', n(U.med[1], 0) + ' €/mes', sg(var1('med', 1), 1) + ' % en un año · 14 pagas'],
          ['Trabajadores por pensión', n(r[3], 2), n(R[0][3], 2) + ' en ' + R[0][0].slice(0, 4) + ' · ' + mes(r[0])],
          ['Gasto en pensiones', n(g[1], 1) + ' %', 'del PIB · UE: ' + n(g[2], 1) + ' % · ' + g[0]],
          ['Fondo de Reserva', n(f[1]) + ' M€', 'a final de ' + f[0] + ' · máximo: ' + n(Math.max.apply(null, col(F, 1))) + ' M€']]);

    chartG('ratio', { type: 'bar', data: { labels: R.map(function (x) { return x[0].slice(0, 4); }), datasets: [linea('Afiliados por pensión', col(R, 3), COL.ok, { yAxisID: 'y1' }), { label: 'Afiliados', data: col(R, 1), backgroundColor: COL.blue }, { label: 'Pensiones', data: col(R, 2), backgroundColor: COL.acc }] },
      options: { interaction: idx, plugins: { legend: leyenda, tooltip: { callbacks: { title: function (t) { return mes(R[t[0].dataIndex][0]); }, label: function (t) { return t.dataset.label + ': ' + n(t.parsed.y, t.datasetIndex ? 0 : 2); } } } }, scales: { x: sinX, y: { min: 0, ticks: { callback: function (x) { return n(x / 1e6) + ' M'; } } }, y1: { position: 'right', min: 0, max: 2.5, grid: { drawOnChartArea: false }, ticks: { callback: function (x) { return n(x, 1); } } } } } });
    leyendaGob('gob-ratio', +R[0][0].slice(0, 4), +r[0].slice(0, 4), 'pesan más el empleo y la edad de la población.');
    $('#ration').textContent = 'Personas afiliadas a la Seguridad Social por cada pensión contributiva, en diciembre de cada año y en ' + mes(r[0]) + '.';
    var MT = { n: ['num', 1, 0, '', 'Pensiones que se pagan de cada tipo.'], i: ['imp', 1000, 0, ' M€', 'Lo que cuesta cada tipo al mes.'], m: ['med', 1, 0, ' €', 'Euros al mes de media, en catorce pagas.'] };
    tabs('tipot', [['n', 'Número'], ['i', 'Nómina'], ['m', 'Media']], function (k) {
      var m = MT[k], v = U[m[0]].slice(0, 5).map(function (x) { return x / m[1]; });
      chart('tipo', { type: 'bar', data: { labels: D.clases.map(function (x) { return x === 'Incapacidad permanente' ? ['Incapacidad', 'permanente'] : x === 'Favor de familiares' ? ['Favor de', 'familiares'] : x; }), datasets: [{ data: v, backgroundColor: COL.acc }] },
        options: { indexAxis: 'y', plugins: { legend: { display: false }, tooltip: { callbacks: { label: function (t) { return n(t.parsed.x, m[2]) + m[3] + ' (' + sg(var1(m[0], t.dataIndex), 1) + ' % en un año)'; } } } }, scales: { x: { ticks: { maxTicksLimit: 6, callback: function (x) { return k === 'n' ? n(x / 1e6) + ' M' : n(x) + m[3]; } } }, y: { grid: { display: false } } } } });
      $('#tipon').textContent = m[4] + ' ' + n(P.minimos / P.total * 100, 0) + ' de cada 100 pensionistas cobran un complemento para llegar a la pensión mínima.';
    });

    var mm = function (k) { return C.map(function (x) { return x[k]; }); };
    chartG('cuentas', { type: 'bar', data: { labels: col(C, 0), datasets: [linea('Gasto total', mm(4), COL.bad, { stack: 'g' }), { label: 'Cotizaciones', data: mm(1), backgroundColor: COL.blue, stack: 'i' }, { label: 'Transferencias de otras administraciones', data: mm(2), backgroundColor: COL.acc, stack: 'i' }, { label: 'Otros ingresos', data: mm(3), backgroundColor: COL.mut, stack: 'i' }] },
      options: { interaction: idx, plugins: { legend: leyenda, tooltip: { callbacks: { label: function (t) { return t.dataset.label + ': ' + n(t.parsed.y) + ' M€'; }, afterBody: function (t) { return 'Saldo: ' + sg(C[t[0].dataIndex][5]) + ' M€'; } } } }, scales: { x: Object.assign({ stacked: true }, sinX), y: { stacked: true, min: 0, ticks: { callback: function (x) { return n(x / 1000) + ' mil M€'; } } } } } });
    leyendaGob('gob-cuentas', C[0][0], c[0], 'influyen el empleo, los sueldos y las crisis.');
    $('#cuentasn').textContent = 'En ' + c[0] + ' las cotizaciones cubrieron el ' + n(c[1] / c[4] * 100) + ' % del gasto y otras administraciones, sobre todo el Estado, aportaron ' + n(c[2]) + ' M€. El saldo fue de ' + sg(c[5]) + ' M€. Son las cuentas de toda la Seguridad Social: incluyen el paro, las bajas y otras prestaciones, no solo las pensiones.';
    chartG('gasto', { type: 'line', data: { labels: col(G, 0), datasets: [linea('España', col(G, 1), COL.acc), linea('Unión Europea', col(G, 2), COL.blue)] },
      options: { interaction: idx, plugins: { legend: leyenda, tooltip: { callbacks: { label: function (t) { return t.dataset.label + ': ' + n(t.parsed.y, 1) + ' % del PIB'; } } } }, scales: { x: sinX, y: Object.assign({ min: 0 }, pct) } } });
    leyendaGob('gob-gasto', G[0][0], g[0], 'el porcentaje sube también cuando cae el PIB, como en 2009 y 2020.');
    $('#gaston').textContent = 'En porcentaje del PIB. Incluye todas las pensiones, también las de los funcionarios y las no contributivas. Eurostat marca parte de los datos como estimados o provisionales.';
    chartG('fondo', { type: 'bar', data: { labels: col(F, 0), datasets: [{ data: col(F, 1), backgroundColor: COL.acc }] },
      options: { interaction: idx, plugins: { legend: { display: false }, tooltip: { callbacks: { label: function (t) { return n(t.parsed.y) + ' M€'; } } } }, scales: { x: sinX, y: { min: 0, ticks: { callback: function (x) { return n(x / 1000) + ' mil M€'; } } } } } });
    leyendaGob('gob-fondo', F[0][0], f[0], 'entre 2012 y 2019 se usó para pagar pensiones; desde 2023 lo alimenta una cotización nueva.');
    $('#fondon').textContent = 'Valor a 31 de diciembre. Lo que había a final de ' + f[0] + ' equivale a ' + n(f[1] / (U.imp[5] / 1000), 1) + ' veces la nómina de ' + mes(D.fecha) + '.';

    var S = D.jubilacion_sexo;
    chart('sexo', { type: 'bar', data: { labels: col(S, 0), datasets: [{ label: 'Hombres', data: col(S, 2), backgroundColor: COL.blue }, { label: 'Mujeres', data: col(S, 3), backgroundColor: COL.acc }] },
      options: { interaction: idx, plugins: { legend: leyenda, tooltip: { callbacks: { label: function (t) { return t.dataset.label + ': ' + n(t.parsed.y) + ' €/mes'; } } } }, scales: { x: sinX, y: { min: 0, ticks: { callback: function (x) { return n(x) + ' €'; } } } } } });
    $('#sexon').textContent = 'La jubilación media de las mujeres es un ' + n((1 - S[0][3] / S[0][2]) * 100) + ' % más baja que la de los hombres. La de un autónomo es un ' + n((1 - S[2][1] / S[1][1]) * 100) + ' % más baja que la del Régimen General. Datos de ' + mes(D.fecha_detalle) + '.';
    var E = D.edad.serie, e = ult(E);
    chart('edad', { type: 'bar', data: { labels: col(E, 0), datasets: [linea('Edad media', col(E, 1), COL.acc, { yAxisID: 'y1' }), { label: '% que se jubila antes de los 65', data: col(E, 2), backgroundColor: COL.blue }] },
      options: { interaction: idx, plugins: { legend: leyenda, tooltip: { callbacks: { label: function (t) { return t.dataset.label + ': ' + n(t.parsed.y, 1) + (t.datasetIndex ? ' %' : ' años'); } } } }, scales: { x: sinX, y: Object.assign({ min: 0 }, pct), y1: { position: 'right', min: 63, max: 66, grid: { drawOnChartArea: false }, ticks: { stepSize: 1, callback: function (x) { return n(x) + ' años'; } } } } } });
    $('#edadn').textContent = 'Nuevas jubilaciones de cada año' + (D.fecha_detalle.slice(5) === '01' ? '' : '; ' + e[0] + ' es un año incompleto') + '. El eje de la edad empieza en 63 años.';

    var J = D.proyeccion;
    var en = function (s) { return s.map(function (x) { return { x: x[0], y: x[1] }; }); };
    chart('proy', { type: 'line', data: { datasets: [linea('Comisión Europea (2024)', en(J.comision), COL.acc), linea('AIReF (2026)', en(J.airef), COL.blue, { borderDash: [5, 4], pointRadius: 4 })] },
      options: { interaction: { mode: 'nearest', intersect: false }, plugins: { legend: leyenda, tooltip: { callbacks: { title: function (t) { return String(t[0].parsed.x); }, label: function (t) { return t.dataset.label + ': ' + n(t.parsed.y, 1) + ' % del PIB'; } } } }, scales: { x: { type: 'linear', min: 2020, max: 2070, grid: { display: false }, ticks: { stepSize: 10, callback: function (x) { return String(x); } } }, y: Object.assign({ min: 0 }, pct) } } });
    $('#proyn').textContent = 'Gasto público en pensiones, en porcentaje del PIB. Son proyecciones, no previsiones seguras: dependen de la natalidad, la inmigración, el empleo y de que no cambien las leyes. De la AIReF solo se muestran 2025 y 2050.';
    var Q = D.dependencia.serie;
    chart('dep', { type: 'line', data: { labels: col(Q, 0), datasets: [[1, 'España', COL.acc], [2, 'Unión Europea', COL.blue]].map(function (x) { return linea(x[1], col(Q, x[0]), x[2], { segment: { borderDash: function (s) { return Q[s.p1DataIndex][0] > D.dependencia.observado ? [5, 4] : undefined; } } }); }) },
      options: { interaction: idx, plugins: { legend: leyenda, tooltip: { callbacks: { label: function (t) { return t.dataset.label + ': ' + n(t.parsed.y, 1) + (Q[t.dataIndex][0] > D.dependencia.observado ? ' (proyección)' : ''); } } } }, scales: { x: sinX, y: { min: 0 } } } });
    $('#depn').textContent = 'Personas de 65 años o más por cada 100 de 15 a 64. Desde ' + D.dependencia.observado + ', en línea discontinua, es una proyección de Eurostat.';

    var V = D.revalorizacion.serie;
    chart('reval', { type: 'bar', data: { labels: col(V, 0), datasets: [{ data: col(V, 1), backgroundColor: COL.ok }] }, options: { plugins: { legend: { display: false }, tooltip: { callbacks: { label: function (t) { return '+' + n(t.parsed.y, 1) + ' %'; } } } }, scales: { x: sinX, y: Object.assign({ min: 0 }, pct) } } });
    $('#revaln').textContent = 'Subida general de las contributivas en enero. Desde 2022 la ley la liga a la inflación media de los doce meses anteriores. Las mínimas suelen subir más.' + (ult(V)[0] > +D.fecha.slice(0, 4) ? ' La de ' + ult(V)[0] + ' está aprobada por decreto y debe convalidarla la Diputación Permanente del Congreso.' : '');
    var Z = D.gasto.paises; $('#paisa').textContent = '(% del PIB, ' + g[0] + ')';
    chart('paises', { type: 'bar', data: { labels: col(Z, 0), datasets: [{ data: col(Z, 1), backgroundColor: Z.map(function (x) { return x[0] === 'España' ? COL.acc : '#33456b'; }) }] },
      options: { indexAxis: 'y', plugins: { legend: { display: false }, tooltip: { callbacks: { label: function (t) { return n(t.parsed.x, 1) + ' % del PIB'; } } } }, scales: { x: pct, y: { grid: { display: false }, ticks: { autoSkip: false, font: { size: 11 } } } } } });

    var K = D.ccaa;
    $('#ccaa').innerHTML = K.slice().sort(function (x, y) { return y.jub - x.jub; }).map(function (x) { return '<tr><td>' + esc(x.n) + '</td><td>' + n(x.num) + '</td><td>' + n(x.imp, 1) + ' M€</td><td>' + n(x.med) + ' €</td><td>' + n(x.jub) + ' €</td><td>' + n(x.afi, 2) + '</td></tr>'; }).join('');
    $('#ccaan').textContent = 'Datos de ' + mes(D.fecha_detalle) + '; afiliados, de ' + mes(D.afiliacion_ccaa) + '. La pensión media depende sobre todo de los sueldos y los años cotizados en cada territorio.';
    mapaCcaa(geo, K, { j: ['Jubilación media', function (x) { return Math.round(x.jub); }, ' €'], a: ['Afiliados por pensión', function (x) { return x.afi; }, ''], m: ['Pensión media', function (x) { return Math.round(x.med); }, ' €'] });
    [['f1', D.fondo.url], ['f2', J.url_comision], ['f3', J.url_airef], ['f4', D.revalorizacion.url]].forEach(function (x) { $('#' + x[0]).href = x[1]; });
  }

  /* ================= Presupuestos ================= */
  function presupuestos(D) {
    GOB = D.gobiernos; base();
    var n = function (v, d) { return v == null ? '–' : Number(v).toLocaleString('es-ES', { minimumFractionDigits: d || 0, maximumFractionDigits: d || 0, useGrouping: 'always' }); };
    var col = function (s, k) { return s.map(function (x) { return x[k]; }); }, ult = function (s) { return s[s.length - 1]; }, suma = function (s, k) { return s.reduce(function (a, x) { return a + x[k]; }, 0); };
    var MESES = 'enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre'.split(' ');
    var idx = { mode: 'index', intersect: false }, pct = { ticks: { callback: function (x) { return n(x) + ' %'; } } }, mil = { ticks: { callback: function (x) { return n(x / 1000) + ' mil M€'; } } }, sinX = { grid: { display: false } };
    var linea = function (label, data, color, mas) { return Object.assign({ type: 'line', label: label, data: data, borderColor: color, backgroundColor: color, borderWidth: 2.5, pointRadius: 2, pointHoverRadius: 4, tension: .2 }, mas || {}); };
    var L = D.leyes, V = D.vigencia.serie, v = ult(V), C = D.cuentas.serie, c = ult(C), T = ult(D.trimestre.serie), E = D.ejecucion.serie, e = ult(E), l = ult(L), tri = T[0].slice(6) + '.º trimestre de ' + T[0].slice(0, 4);
    var parte = function (s) { var p = s.split(' '), r = [''], k; p.forEach(function (x) { k = r.length - 1; if ((r[k] + ' ' + x).length > (innerWidth < 640 ? 19 : 30) && r[k]) r.push(x); else r[k] += (r[k] ? ' ' : '') + x; }); return r; };
    $('#fecha').textContent = 'Presupuesto en vigor: ' + v[1] + ' · Cuentas: ' + c[0] + ' · Deuda: ' + tri;
    kpis([['Presupuesto en vigor', 'El de ' + v[1], n(l.total) + ' M€ · ' + (v[1] === v[0] ? 'aprobado para este año' : v[0] - v[1] === 1 ? 'prorrogado en ' + v[0] : 'prorrogado ' + (v[0] - v[1]) + ' años')],
          ['Gasto público total', n(c[2]) + ' M€', n(c[2] / D.pib * 100, 1) + ' % del PIB · ' + c[0]],
          [c[3] < 0 ? 'Déficit' : 'Superávit', n(Math.abs(c[3])) + ' M€', n(Math.abs(c[7]), 1) + ' % del PIB · ' + c[0]],
          ['Deuda pública', n(T[2], 1) + ' %', 'del PIB · ' + n(T[1]) + ' M€ · ' + T[0].slice(6) + '.º trim. ' + T[0].slice(0, 4)],
          ['Intereses de la deuda', n(c[4]) + ' M€', n(c[4] / c[1] * 100, 1) + ' % de los ingresos · ' + c[0]]]);

    var GP = D.grupos, PAL9 = [COL.acc, COL.blue, COL.bad, '#fb923c', '#a78bfa', '#94a3b8', COL.ok, '#22d3ee', '#475569'];
    tabs('apilt', [['m', 'Millones'], ['p', '% del total']], function (k) {
      var val = function (x, i) { return k === 'm' ? x[i + 1] : x[i + 1] / x.slice(1).reduce(function (a, y) { return a + y; }, 0) * 100; };
      chart('apil', { type: 'bar', data: { labels: col(GP.serie, 0), datasets: GP.nombres.map(function (g, i) { return { label: g, data: GP.serie.map(function (x) { return val(x, i); }), backgroundColor: PAL9[i] }; }) },
        options: { interaction: idx, plugins: { legend: leyenda, tooltip: { itemSort: function (a, b) { return b.datasetIndex - a.datasetIndex; }, callbacks: { label: function (t) { return t.dataset.label + ': ' + (k === 'm' ? n(t.parsed.y) + ' M€' : n(t.parsed.y, 1) + ' %'); } } } }, scales: { x: Object.assign({ stacked: true }, sinX), y: Object.assign({ stacked: true, min: 0 }, k === 'm' ? mil : Object.assign({ max: 100 }, pct)) } } });
    });
    var P0 = L[0], pe = function (x) { return x.politicas.filter(function (p) { return p[0] === 'Pensiones'; })[0][1]; };
    $('#apiln').textContent = 'Solo aparecen los años con presupuesto propio. Las pensiones han pasado de ' + n(pe(P0) / P0.total * 100) + ' de cada 100 € en ' + P0.anio + ' a ' + n(pe(l) / l.total * 100) + ' en ' + l.anio + '. No incluye la devolución de deuda que vence.';
    var Q = l.politicas.slice().sort(function (a, b) { return b[1] - a[1]; });
    chart('pol', { type: 'bar', data: { labels: Q.map(function (x) { var p = parte(x[0]); return p.length > 2 ? [p[0], p[1] + '…'] : p; }), datasets: [{ data: col(Q, 1), backgroundColor: COL.acc }] },
      options: { indexAxis: 'y', plugins: { legend: { display: false }, tooltip: { callbacks: { title: function (t) { return Q[t[0].dataIndex][0]; }, label: function (t) { return n(t.parsed.x) + ' M€ (' + n(t.parsed.x / l.total * 100, 1) + ' %)'; } } } }, scales: { x: Object.assign({}, mil, { ticks: { maxTicksLimit: 5, callback: mil.ticks.callback } }), y: { grid: { display: false }, ticks: { autoSkip: false, font: { size: 10 } } } } } });
    $('#poln').textContent = 'Gasto por políticas de la ' + l.ley + ', la última aprobada. Sanidad y educación pesan poco porque las pagan sobre todo las comunidades.';
    var por = {}; L.forEach(function (x) { por[x.anio] = x; });
    $('#leyes').innerHTML = V.slice().reverse().map(function (x) {
      var y = por[x[1]], est = x[2] === null ? '<span class="pill warn">Prorrogado</span>' : x[2] ? '<span class="pill warn">Desde el ' + +x[2].slice(8) + ' de ' + MESES[x[2].slice(5, 7) - 1] + '</span>' : '<span class="pill">A tiempo</span>';
      return '<tr><td>' + x[0] + '</td><td><a href="https://www.boe.es/buscar/doc.php?id=' + y.ref + '">' + (x[2] === null ? 'El de ' + x[1] : esc(y.ley.replace('Ley ', ''))) + '</a></td><td>' + est + '</td><td>' + (x[2] === null ? '–' : n(y.total) + ' M€') + '</td></tr>';
    }).join('');

    chart('ejec', { type: 'bar', data: { labels: E.map(function (x) { return x[1] < 12 ? [String(x[0]), 'hasta ' + MESES[x[1] - 1].slice(0, 3)] : String(x[0]); }), datasets: [{ label: 'Presupuesto inicial', data: col(E, 2), backgroundColor: COL.mut }, { label: 'Presupuesto tras los cambios', data: col(E, 3), backgroundColor: COL.blue }, { label: 'Gastado', data: col(E, 4), backgroundColor: COL.acc }] },
      options: { interaction: idx, plugins: { legend: leyenda, tooltip: { callbacks: { label: function (t) { return t.dataset.label + ': ' + n(t.parsed.y) + ' M€'; } } } }, scales: { x: sinX, y: Object.assign({ min: 0 }, mil) } } });
    $('#ejecn').textContent = 'Solo el Estado, sin la Seguridad Social ni la deuda pública. ' + (e[1] < 12 ? 'En ' + e[0] + ', los cambios durante el año ' + (e[3] < e[2] ? 'recortan' : 'amplían') + ' el presupuesto inicial en ' + n(Math.abs(e[3] - e[2])) + ' M€; hasta ' + MESES[e[1] - 1] + ' se había gastado el ' + n(e[4] / e[3] * 100) + ' %. ' : '') + 'Desde 2021 incluye fondos europeos. Los datos de ' + E.filter(function (x) { return x[5]; }).map(function (x) { return x[0]; }).join(', ').replace(/, (\d+)$/, ' y $1') + ' son avances.';
    var F = D.funciones;
    chart('cien', { type: 'bar', data: { labels: F.datos.map(function (x) { return parte(x[0]); }), datasets: [{ data: F.datos.map(function (x) { return x[1] / F.total * 100; }), backgroundColor: F.datos.map(function (x) { return x[0].indexOf('Intereses') === 0 ? COL.bad : COL.acc; }) }] },
      options: { indexAxis: 'y', plugins: { legend: { display: false }, tooltip: { callbacks: { label: function (t) { return n(t.parsed.x, 1) + ' € de cada 100 (' + n(F.datos[t.dataIndex][1]) + ' M€)'; } } } }, scales: { x: { ticks: { callback: function (x) { return n(x) + ' €'; } } }, y: { grid: { display: false }, ticks: { autoSkip: false, font: { size: 10 } } } } } });
    var cf = C.filter(function (x) { return x[0] === F.anio; })[0];
    $('#cienn').textContent = 'Todas las administraciones en ' + F.anio + ', último año con este detalle.' + (cf && cf[3] < 0 ? ' De cada 100 € gastados, ' + n(-cf[3] / cf[2] * 100, 1) + ' se pagaron con deuda nueva.' : '');

    var an = col(C, 0);
    chartG('saldo', { type: 'line', data: { labels: an, datasets: [linea('Ingresos', col(C, 1), COL.ok), linea('Gastos', col(C, 2), COL.bad)] },
      options: { interaction: idx, plugins: { legend: leyenda, tooltip: { callbacks: { label: function (t) { return t.dataset.label + ': ' + n(t.parsed.y) + ' M€'; }, afterBody: function (t) { var x = C[t[0].dataIndex]; return 'Saldo: ' + n(x[3]) + ' M€ (' + n(x[7], 1) + ' % del PIB)'; } } } }, scales: { x: sinX, y: Object.assign({ min: 0 }, mil) } } });
    leyendaGob('gob-saldo', an[0], c[0], 'las crisis bajan los ingresos y suben el gasto en paro y ayudas.');
    var sup = C.filter(function (x) { return x[3] > 0; }).map(function (x) { return x[0]; });
    $('#saldon').textContent = 'Estado, Seguridad Social, comunidades y ayuntamientos. Desde ' + an[0] + ' solo hubo superávit en ' + sup.join(', ').replace(/, (\d+)$/, ' y $1') + '.';
    chartG('deuda', { type: 'line', data: { labels: an, datasets: [linea('Deuda pública', col(C, 6), COL.acc, { fill: false })] },
      options: { interaction: idx, plugins: { legend: { display: false }, tooltip: { callbacks: { label: function (t) { return n(t.parsed.y, 1) + ' % del PIB (' + n(C[t.dataIndex][5]) + ' M€)'; } } } }, scales: { x: sinX, y: Object.assign({ min: 0 }, pct) } } });
    leyendaGob('gob-deuda', an[0], c[0], 'el porcentaje depende también de cuánto crece la economía.');
    $('#deudan').textContent = 'A final de cada año. El último dato, del ' + tri + ', es del ' + n(T[2], 1) + ' % del PIB: ' + n(T[1]) + ' M€.';
    chartG('prim', { type: 'bar', data: { labels: an, datasets: [{ label: 'Déficit antes de intereses', data: C.map(function (x) { return -(x[3] + x[4]); }), backgroundColor: COL.blue }, { label: 'Intereses de la deuda', data: col(C, 4), backgroundColor: COL.bad }] },
      options: { interaction: idx, plugins: { legend: leyenda, tooltip: { callbacks: { label: function (t) { return t.dataset.label + ': ' + n(t.parsed.y) + ' M€'; } } } }, scales: { x: Object.assign({ stacked: true }, sinX), y: Object.assign({ stacked: true }, mil) } } });
    leyendaGob('gob-prim', an[0], c[0], 'los intereses pagan deuda de todos los gobiernos anteriores.');
    var pr = c[3] + c[4];
    $('#primn').textContent = 'Las barras por debajo de cero son superávit antes de pagar intereses. En ' + c[0] + ', sin intereses, ' + (Math.abs(pr) < 1000 ? 'las cuentas habrían quedado casi en equilibrio (' + n(pr) + ' M€).' : 'habría habido un ' + (pr < 0 ? 'déficit' : 'superávit') + ' de ' + n(Math.abs(pr)) + ' M€.');
    chartG('inte', { type: 'bar', data: { labels: an, datasets: [linea('% de los ingresos públicos', C.map(function (x) { return x[4] / x[1] * 100; }), COL.acc, { yAxisID: 'y1' }), { label: 'Intereses', data: col(C, 4), backgroundColor: COL.bad }] },
      options: { interaction: idx, plugins: { legend: leyenda, tooltip: { callbacks: { label: function (t) { return t.dataset.label + ': ' + (t.datasetIndex ? n(t.parsed.y) + ' M€' : n(t.parsed.y, 1) + ' %'); } } } }, scales: { x: sinX, y: Object.assign({ min: 0 }, mil), y1: Object.assign({ position: 'right', min: 0, grid: { drawOnChartArea: false } }, pct) } } });
    leyendaGob('gob-inte', an[0], c[0], 'pesan más los tipos de interés y la deuda acumulada.');
    $('#inten').textContent = 'En ' + c[0] + ', ' + n(c[4] / c[1] * 100, 1) + ' de cada 100 € que ingresaron las administraciones se fueron en intereses.';

    var barras = function (id, X, tot) {
      chart(id, { type: 'bar', data: { labels: X.map(function (x) { return parte(x[0]); }), datasets: [{ data: col(X, 1), backgroundColor: COL.acc }] },
        options: { indexAxis: 'y', plugins: { legend: { display: false }, tooltip: { callbacks: { label: function (t) { return n(t.parsed.x) + ' M€' + (tot ? ' (' + n(t.parsed.x / tot * 100, 1) + ' %)' : ''); } } } }, scales: { x: { ticks: { maxTicksLimit: 5, callback: mil.ticks.callback } }, y: { grid: { display: false }, ticks: { autoSkip: false } } } } });
    };
    barras('admin', D.administraciones.datos);
    $('#adminn').textContent = 'A final de ' + D.administraciones.anio + '. Suman más que el total porque unas administraciones se deben dinero a otras: buena parte de la deuda de comunidades y Seguridad Social es con el Estado.';
    var te = D.tenedores, tt = suma(te.datos, 1); barras('tened', te.datos, tt);
    $('#tenedn').textContent = 'A final de ' + te.anio + '. Inversores y organismos de fuera de España tienen el ' + n(te.datos[0][1] / tt * 100) + ' % de la deuda.';
    var Z = D.paises.datos.concat([['Media UE', D.paises.ue]]).sort(function (a, b) { return b[1] - a[1]; }); $('#paisa').textContent = '(% del PIB, ' + D.paises.anio + ')';
    chart('paises', { type: 'bar', data: { labels: col(Z, 0), datasets: [{ data: col(Z, 1), backgroundColor: Z.map(function (x) { return x[0] === 'España' ? COL.acc : x[0] === 'Media UE' ? COL.blue : '#33456b'; }) }] },
      options: { indexAxis: 'y', plugins: { legend: { display: false }, tooltip: { callbacks: { label: function (t) { return n(t.parsed.x, 1) + ' % del PIB'; } } } }, scales: { x: pct, y: { grid: { display: false }, ticks: { autoSkip: false, font: { size: 11 } } } } } });
    $('#f1').href = D.ejecucion.url;
  }

  /* ================= Ayudas ================= */
  function ayudas(D) {
    GOB = D.gobiernos; base();
    var n = function (v, d) { return v == null ? '–' : Number(v).toLocaleString('es-ES', { minimumFractionDigits: d || 0, maximumFractionDigits: d || 0, useGrouping: 'always' }); };
    var col = function (s, k) { return s.map(function (x) { return x[k]; }); }, ult = function (s) { return s[s.length - 1]; }, suma = function (x, a, b) { return x.slice(a, b).reduce(function (t, y) { return t + y; }, 0); };
    var MESES = 'enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre'.split(' '), dia = function (f) { return +f.slice(8) + ' de ' + MESES[f.slice(5, 7) - 1] + ' de ' + f.slice(0, 4); }, corta = function (f) { return +f.slice(8) + ' ' + MESES[f.slice(5, 7) - 1].slice(0, 3) + ' ' + f.slice(0, 4); };
    var idx = { mode: 'index', intersect: false }, mil = { ticks: { maxTicksLimit: 6, callback: function (x) { return n(x / 1000) + ' mil M€'; } } }, sinX = { grid: { display: false } }, eur = { label: function (t) { return t.dataset.label + ': ' + n(t.chart.options.indexAxis === 'y' ? t.parsed.x : t.parsed.y) + ' M€'; } };
    var parte = function (s) { var r = [''], m = innerWidth < 640 ? 19 : 30; s.split(' ').forEach(function (x) { var k = r.length - 1; if ((r[k] + ' ' + x).length > m && r[k]) r.push(x); else r[k] += (r[k] ? ' ' : '') + x; }); return r.length > 2 ? [r[0], r[1] + '…'] : r; };
    var ejeY = { stacked: true, grid: { display: false }, ticks: { autoSkip: false, font: { size: 10 } } };
    var C = D.convocatorias, H = D.hogares, h = ult(H.serie), P = D.produccion.serie, p = ult(P), B = D.beneficiarios, bc = B.serie.filter(function (x) { return x[0] === B.tops.anio; })[0], b = ult(B.serie), hoy = new Date().toLocaleDateString('sv-SE');
    $('#fecha').textContent = 'Convocatorias: hasta el ' + dia(C.hasta) + ' · Gasto: ' + h[0];
    $('#fbd').textContent = dia(C.hasta);
    $('#errata').textContent = (C.erratas.length ? 'La convocatoria ' + C.erratas.join(', ') + ' figura en la base con 80.000 M€ por error; aquí se usa el importe de su extracto oficial, 80 M€. ' : '') + (C.dudosas.length ? 'No se suma el importe de ' + C.dudosas.join(', ') + ', que parece un error de la base y está por revisar. ' : '') + (C.repetidas[0] ? 'Las ayudas registradas varias veces cuentan una sola: ' + n(C.repetidas[0]) + ' fichas repetidas, por ' + n(C.repetidas[1]) + ' M€. ' : '');

    var A = D.abiertas.datos.map(function (x) {
      var o = { cod: x[0], fecha: x[1], tit: x[2], org: x[3], para: x[4], imp: x[5], plazo: '', orden: x[7] || '9999', ok: true, firme: true }, dias = x[7] ? Math.round((new Date(x[7]) - new Date(hoy)) / 864e5) : null;
      if (x[7]) { o.ok = dias >= 0; o.plazo = x[6] && x[6] > hoy ? '<span class="pill">Del ' + corta(x[6]) + ' al ' + corta(x[7]) + '</span>' : '<span class="pill warn">' + (dias === 0 ? 'Acaba hoy' : dias === 1 ? 'Acaba mañana' : 'Hasta el ' + corta(x[7])) + '</span>'; }
      else if (x[9]) { o.firme = false; o.plazo = 'Publicada el ' + corta(x[1]) + '. ' + (x[8] ? esc(x[8]) + '. ' : '') + 'Consta como abierta, sin fecha límite.'; }
      else { o.firme = false; o.plazo = 'Publicada el ' + corta(x[1]) + '. ' + esc(x[8] || 'Sin plazo indicado'); }
      return o;
    }).filter(function (x) { return x.ok; }).sort(function (x, y) { return y.firme - x.firme || (x.orden < y.orden ? -1 : x.orden > y.orden ? 1 : y.fecha < x.fecha ? -1 : 1); });
    var firmes = A.filter(function (x) { return x.firme; }).length;
    kpis([['Ayudas con plazo', n(firmes), 'del Estado, con fecha límite'],
          ['Convoca el Estado', n(C.importe) + ' M€', n(C.n) + ' convocatorias en 12 meses'],
          ['Concesión directa', n(C.directa / C.importe * 100) + ' %', 'del dinero que convoca el Estado'],
          ['Ayudas a hogares', n(suma(h, 1, 6)) + ' M€', h[0] + ', sin jubilación ni viudedad'],
          ['Empresas e inversión', n(p[1] + p[2]) + ' M€', p[0] + ', todas las administraciones']]);
    var PARA = [['', 'Todas'], ['Particulares', 'Particulares'], ['Pymes y autónomos', 'Pymes y autónomos'], ['Grandes empresas', 'Grandes empresas'], ['Entidades sin ánimo de lucro y administraciones', 'Entidades']];
    tabs('filtro', PARA, function (k) {
      var X = A.filter(function (x) { return !k || x.para.indexOf(k) >= 0; });
      $('#tb').innerHTML = X.map(function (x) {
        return '<tr><td style="white-space:normal;min-width:230px"><a href="https://www.infosubvenciones.es/bdnstrans/GE/es/convocatorias/' + x.cod + '">' + esc(x.tit) + '</a><div style="margin-top:5px;font-weight:400">' + x.plazo + '</div></td><td>' + (x.imp >= 1 ? n(x.imp, 1) + ' M€' : n(x.imp * 1e6) + ' €') + '</td><td style="white-space:normal;min-width:130px">' + esc(x.para.join(', ').replace('Entidades sin ánimo de lucro y administraciones', 'Entidades')) + '</td><td style="white-space:normal;min-width:130px">' + esc(x.org) + '</td></tr>';
      }).join('') || '<tr><td colspan="4">Ahora no hay ninguna de este tipo.</td></tr>';
    });
    $('#tbn').textContent = 'Solo ayudas del Estado que se reparten por concurso. Primero, las ' + firmes + ' con fecha límite (algunas aún no han abierto); después, las que no la indican, casi siempre porque el plazo cuenta desde que salen en el BOE: comprueba en el enlace si siguen abiertas. Comunidades y ayuntamientos publican muchas más, en la misma base de datos. «Entidades» son asociaciones, fundaciones y administraciones.';

    var CH = ['#a78bfa', COL.blue, COL.ok, COL.acc, COL.mut], an = col(H.serie, 0);
    chartG('hogar', { type: 'bar', data: { labels: an, datasets: H.campos.slice(1, 6).map(function (g, i) { return { label: g, data: col(H.serie, i + 1), backgroundColor: CH[i] }; }) },
      options: { interaction: idx, plugins: { legend: leyenda, tooltip: { callbacks: Object.assign({ footer: function (t) { return 'Total: ' + n(suma(H.serie[t[0].dataIndex], 1, 6)) + ' M€'; } }, eur) } }, scales: { x: Object.assign({ stacked: true }, sinX), y: Object.assign({ stacked: true, min: 0 }, mil) } } });
    leyendaGob('gob-hogar', an[0], h[0], 'el gasto en paro sube con las crisis, gobierne quien gobierne.');
    $('#hogarn').textContent = 'Todas las administraciones. No suma las pensiones de jubilación, viudedad y orfandad, que en ' + h[0] + ' fueron ' + n(h[6]) + ' M€. «Enfermedad e incapacidad» incluye bajas y pensiones de incapacidad; «Paro» incluye los ERTE.';
    chartG('prod', { type: 'bar', data: { labels: col(P, 0), datasets: [{ label: 'Subvenciones a la producción', data: col(P, 1), backgroundColor: COL.acc }, { label: 'Ayudas a la inversión', data: col(P, 2), backgroundColor: COL.blue }] },
      options: { interaction: idx, plugins: { legend: leyenda, tooltip: { callbacks: eur } }, scales: { x: Object.assign({ stacked: true }, sinX), y: Object.assign({ stacked: true, min: 0 }, mil) } } });
    leyendaGob('gob-prod', P[0][0], p[0], 'influyen también las crisis y los fondos europeos.');
    $('#prodn').textContent = 'Todas las administraciones. Las primeras abaratan producir o vender (transporte, energía, contratación); las segundas pagan parte de una inversión.';

    var O = C.organos;
    chart('org', { type: 'bar', data: { labels: O.map(function (x) { return parte(x[0]); }), datasets: [{ label: 'Por concurso', data: col(O, 1), backgroundColor: COL.ok }, { label: 'Concesión directa', data: col(O, 2), backgroundColor: COL.acc }] },
      options: { indexAxis: 'y', interaction: { mode: 'index', intersect: false, axis: 'y' }, plugins: { legend: leyenda, tooltip: { callbacks: Object.assign({ title: function (t) { return O[t[0].dataIndex][0]; }, footer: function (t) { return n(O[t[0].dataIndex][3]) + ' convocatorias'; } }, eur) } }, scales: { x: Object.assign({ stacked: true }, mil), y: ejeY } } });
    $('#orgn').textContent = 'Del ' + dia(C.desde) + ' al ' + dia(C.hasta) + '. En la concesión directa el dinero va a quien cumple los requisitos o a alguien ya elegido, sin comparar solicitudes: así son ' + n(C.n_directa) + ' de las ' + n(C.n) + '. Del total, ' + n(C.prestamos) + ' M€ no son dinero a fondo perdido, sino sobre todo préstamos y avales.';
    var J = C.objetos;
    chart('obj', { type: 'bar', data: { labels: J.map(function (x) { return parte(x[0]); }), datasets: [{ label: 'Convocado', data: col(J, 1), backgroundColor: COL.acc }] },
      options: { indexAxis: 'y', plugins: { legend: { display: false }, tooltip: { callbacks: Object.assign({ title: function (t) { return J[t[0].dataIndex][0]; }, footer: function (t) { return n(J[t[0].dataIndex][2]) + ' convocatorias'; } }, eur) } }, scales: { x: mil, y: { grid: { display: false }, ticks: ejeY.ticks } } } });
    $('#objn').textContent = 'Las mismas convocatorias, por la finalidad que declara cada ministerio. Se dirigen a: ' + C.para.map(function (x) { return x[0].toLowerCase() + ' (' + n(x[1]) + ')'; }).join(', ') + '. Una misma convocatoria puede admitir a varios.';

    var CB = [COL.acc, COL.blue, '#22d3ee', COL.ok, '#a78bfa', COL.mut];
    chart('ben', { type: 'bar', data: { labels: B.serie.map(function (x) { return x[0] === b[0] && String(C.hasta).slice(5) < '12-31' && x[0] === +C.hasta.slice(0, 4) ? [String(x[0]), 'incompleto'] : String(x[0]); }), datasets: B.campos.slice(2).map(function (g, i) { return { label: g, data: col(B.serie, i + 2), backgroundColor: CB[i] }; }) },
      options: { interaction: idx, plugins: { legend: leyenda, tooltip: { callbacks: Object.assign({ footer: function (t) { var x = B.serie[t[0].dataIndex]; return 'Total: ' + n(suma(x, 2)) + ' M€ · ' + n(x[1]) + ' beneficiarios'; } }, eur) } }, scales: { x: Object.assign({ stacked: true }, sinX), y: Object.assign({ stacked: true, min: 0 }, mil) } } });
    $('#benn').textContent = 'Quienes reciben 100.000 € o más en un año, de cualquier administración: ' + n(bc[1]) + ' en ' + bc[0] + ', con ' + n(suma(bc, 2)) + ' M€. «Otros» son cooperativas, comunidades de vecinos y particulares, entre otros. La base solo conserva los últimos años.';
    $('#topa').textContent = '(' + B.tops.anio + ')';
    tabs('topt', [['Empresas', 'Empresas'], ['Ayuntamientos, universidades y otros organismos', 'Organismos'], ['Asociaciones, fundaciones y partidos', 'Asociaciones y partidos']], function (k) {
      var X = B.tops.datos[k];
      chart('top', { type: 'bar', data: { labels: X.map(function (x) { return parte(x[0]); }), datasets: [{ label: 'Ayuda', data: col(X, 1), backgroundColor: COL.acc }] },
        options: { indexAxis: 'y', plugins: { legend: { display: false }, tooltip: { callbacks: { title: function (t) { return X[t[0].dataIndex][0]; }, label: function (t) { return n(t.parsed.x, 1) + ' M€'; } } } }, scales: { x: { ticks: { maxTicksLimit: 6, callback: function (x) { return n(x) + ' M€'; } } }, y: { grid: { display: false }, ticks: ejeY.ticks } } } });
    });
    $('#topn').textContent = 'Nombres tal como figuran en la base oficial. En préstamos y avales cuenta la ventaja que suponen, no el importe entero. No aparecen el Estado ni las comunidades.';

    var S = D.sectores;
    chart('sect', { type: 'bar', data: { labels: S.datos.map(function (x) { return parte(x[0]); }), datasets: [{ label: 'Subvenciones a la producción', data: col(S.datos, 1), backgroundColor: COL.acc }, { label: 'Ayudas a la inversión', data: col(S.datos, 2), backgroundColor: COL.blue }] },
      options: { indexAxis: 'y', interaction: { mode: 'index', intersect: false, axis: 'y' }, plugins: { legend: leyenda, tooltip: { callbacks: eur } }, scales: { x: Object.assign({ stacked: true }, mil), y: ejeY } } });
    $('#sectn').textContent = 'Todas las administraciones en ' + S.anio + ', último año con este detalle. Las ayudas europeas al campo que paga directamente la UE no están incluidas.';
    var N = D.numero;
    chart('num', { type: 'line', data: { labels: col(N, 0), datasets: [['Ayuntamientos y diputaciones', 3, COL.blue], ['Comunidades autónomas', 2, COL.ok], ['Estado', 1, COL.acc]].map(function (x) { return { label: x[0], data: col(N, x[1]), borderColor: x[2], backgroundColor: x[2], borderWidth: 2.5, pointRadius: 2, tension: .2 }; }) },
      options: { interaction: idx, plugins: { legend: leyenda, tooltip: { callbacks: { label: function (t) { return t.dataset.label + ': ' + n(t.parsed.y); } } } }, scales: { x: sinX, y: { min: 0, ticks: { callback: function (x) { return n(x); } } } } } });
    $('#numn').textContent = 'Número de convocatorias registradas, no su importe. Las de ' + ult(N)[0] + ' llegan hasta el ' + dia(C.hasta) + '. La obligación de registrarlas todas empezó en 2016, y ese año constan muchas menos.';
  }

  /* ================= Sindicatos ================= */
  function sindicatos(D) {
    GOB = D.gobiernos; base();
    var n = function (v, d) { return v == null ? '–' : Number(v).toLocaleString('es-ES', { minimumFractionDigits: d || 0, maximumFractionDigits: d || 0, useGrouping: 'always' }); };
    var col = function (s, k) { return s.map(function (x) { return x[k]; }); }, ult = function (s) { return s[s.length - 1]; }, ord = function (s, k) { return s.slice().sort(function (a, b) { return b[k] - a[k]; }); };
    var MESES = 'enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre'.split(' '), dia = function (f) { return +f.slice(8) + ' de ' + MESES[f.slice(5, 7) - 1] + ' de ' + f.slice(0, 4); };
    var idx = { mode: 'index', intersect: false }, sinX = { grid: { display: false } }, ejeY = { grid: { display: false }, ticks: { autoSkip: false, font: { size: 10 } } }, pct = { min: 0, ticks: { callback: function (x) { return n(x) + ' %'; } } };
    var barras = function (id, X, k, color, txt, eje) { return chart(id, { type: 'bar', data: { labels: col(X, 0), datasets: [{ data: col(X, k), backgroundColor: color }] }, options: { indexAxis: 'y', plugins: { legend: { display: false }, tooltip: { callbacks: { label: txt } } }, scales: { x: eje, y: ejeY } } }); };
    var S = D.subvenciones, s = ult(S.serie), as = Object.keys(S.repartos).sort(), a = ult(as), R = S.repartos[a], ra = as[as.length - 2], RA = S.repartos[ra], H = D.huelgas, h = ult(H.serie), F = D.irpf, f = ult(F.serie), f0 = F.serie[0], A = D.afiliacion, af = ult(A.serie), C = D.convenios, cu = ult(C.serie);
    var de = function (r, nif) { return r && r.datos.filter(function (x) { return x[0] === nif; })[0]; }, dos = [R.datos[0], R.datos[1]];

    $('#fecha').textContent = 'Subvención: ' + s[0] + ' · Huelgas: ' + (H.avance[h[0] + 1] ? H.avance[h[0] + 1][0] + ' de ' + (h[0] + 1) : h[0]);
    kpis([['Subvención anual', n(s[1] / 1e6, 1) + ' M€', s[0] + ', la principal del Estado'],
          [dos[0][1] + ' y ' + dos[1][1], n((dos[0][2] + dos[1][2]) / R.delegados * 100, 1) + ' %', 'de los delegados contados en ' + a],
          ['Afiliación', n(af[1], 1) + ' %', 'de los asalariados, ' + af[0]],
          ['Declaran cuota', n(f[2] / 1e6, 2) + ' M', 'declaraciones de la renta de ' + f[0]],
          ['Huelgas', n(h[1]), h[0] + ', con ' + n(h[2] / 1000) + ' mil participantes']]);

    chartG('subv', { type: 'bar', data: { labels: col(S.serie, 0), datasets: [{ label: 'Subvención', data: S.serie.map(function (x) { return x[1] / 1e6; }), backgroundColor: COL.acc }] },
      options: { plugins: { legend: { display: false }, tooltip: { callbacks: { label: function (t) { return n(t.parsed.y, 1) + ' M€'; } } } }, scales: { x: sinX, y: { min: 0, ticks: { callback: function (x) { return n(x) + ' M€'; } } } } } });
    leyendaGob('gob-subv', S.serie[0][0], s[0], 'el importe depende también del presupuesto vigente y de los acuerdos que lo cambian.');
    $('#subvn').textContent = 'Lo que el Ministerio de Trabajo convoca cada año para repartir entre los sindicatos según sus delegados. No incluye las ayudas de comunidades y ayuntamientos ni el dinero para cursos de formación. No descuenta la inflación.';

    var top = R.datos.slice(0, 8), resto = R.datos.slice(8), PC = [COL.bad, COL.blue, COL.acc, COL.ok, '#a78bfa', '#22d3ee', '#fb923c', '#f472b6', COL.mut];
    var T = top.map(function (x) { return [x[1], x[2]]; }).concat([['Otros ' + resto.length, resto.reduce(function (t, x) { return t + x[2]; }, 0)]]);
    chart('repr', { type: 'doughnut', data: { labels: col(T, 0), datasets: [{ data: col(T, 1), backgroundColor: PC, borderColor: '#0d1322' }] },
      options: { plugins: { legend: { position: 'bottom', labels: { boxWidth: 10, font: { size: 11 } } }, tooltip: { callbacks: { label: function (t) { return t.label + ': ' + n(t.parsed) + ' delegados (' + n(t.parsed / R.delegados * 100, 1) + ' %)'; } } } } } });
    $('#repra').textContent = '(' + a + ')';
    $('#reprn').textContent = 'De los ' + n(R.delegados) + ' delegados de los ' + R.datos.length + ' sindicatos que cobraron la subvención de ' + a + '. Los sindicatos que no la pidieron o no cumplían los requisitos no aparecen.';

    $('#tb').innerHTML = R.datos.slice(0, 16).map(function (x) {
      var y = de(RA, x[0]), v = y ? x[2] - y[2] : null;
      return '<tr><td style="white-space:normal;min-width:120px">' + esc(x[1]) + '</td><td>' + n(x[2]) + '</td><td>' + n(x[2] / R.delegados * 100, 1) + ' %</td><td class="' + cls(v) + '">' + (v == null ? 'no consta' : (v > 0 ? '+' : '') + n(v)) + '</td><td>' + n(x[3]) + ' €</td></tr>';
    }).join('');
    $('#tbh').textContent = 'Frente a ' + ra; $('#tbs').textContent = 'Subvención ' + a;
    $('#tbn').textContent = 'Los 16 que más reciben de ' + R.datos.length + '. Delegados a 1 de enero, deducidos del reparto oficial: el dinero se divide a partes iguales entre todos los delegados, a ' + n(R.por_delegado, 2) + ' € cada uno en ' + a + '. «No consta» significa que ese sindicato no figura en el reparto de ' + ra + ', no que careciera de delegados.';

    chart('afil', { type: 'line', data: { labels: col(A.serie, 0), datasets: [{ label: 'España', data: col(A.serie, 1), borderColor: COL.acc, backgroundColor: COL.acc, borderWidth: 2.5, pointRadius: 0, tension: 0 }, { label: 'Media de la OCDE', data: col(A.serie, 2), borderColor: COL.blue, backgroundColor: COL.blue, borderWidth: 2, borderDash: [6, 4], pointRadius: 0, tension: 0 }] },
      options: { interaction: idx, plugins: { legend: leyenda, tooltip: { callbacks: { label: function (t) { return t.dataset.label + ': ' + n(t.parsed.y, 1) + ' %'; } } } }, scales: { x: { grid: { display: false }, ticks: { maxTicksLimit: 10 } }, y: pct } } });
    var mx = ord(A.serie, 1)[0];
    $('#afiln').textContent = 'Porcentaje de asalariados que pertenecen a un sindicato. En España el máximo fue el ' + n(mx[1], 1) + ' % de ' + mx[0] + '. CCOO, UGT y los demás publican su número de afiliados, pero ninguna fuente oficial lo comprueba: por eso no se incluye.';
    barras('pais', A.paises, 2, A.paises.map(function (x) { return x[0] === 'España' ? COL.acc : x[0].indexOf('Media') === 0 ? COL.blue : COL.mut; }), function (t) { return n(t.parsed.x, 1) + ' % en ' + A.paises[t.dataIndex][1]; }, pct);
    var viejos = A.paises.filter(function (x) { return x[1] < af[0]; }).map(function (x) { return x[0] + ', ' + x[1]; });
    $('#paisn').textContent = 'Último dato de cada país' + (viejos.length ? '; los más antiguos: ' + viejos.join('; ') : '') + '. En Suecia, Dinamarca y Bélgica los sindicatos ayudan a gestionar el seguro de paro, lo que anima a afiliarse.';

    chart('cuota', { data: { labels: col(F.serie, 0), datasets: [{ type: 'bar', label: 'Declaraciones con cuota sindical (millones)', data: F.serie.map(function (x) { return x[2] / 1e6; }), backgroundColor: COL.acc, order: 2 }, { type: 'line', label: '% del total (eje derecho)', data: F.serie.map(function (x) { return x[2] / x[1] * 100; }), borderColor: COL.blue, backgroundColor: COL.blue, pointRadius: 2, tension: 0, yAxisID: 'y1', order: 1 }] },
      options: { interaction: idx, plugins: { legend: leyenda, tooltip: { callbacks: { label: function (t) { return t.dataset.yAxisID === 'y1' ? n(t.parsed.y, 1) + ' % de las declaraciones' : n(F.serie[t.dataIndex][2]) + ' declaraciones, ' + n(F.serie[t.dataIndex][3] / 1e6) + ' M€'; } } } }, scales: { x: sinX, y: { min: 0, ticks: { callback: function (x) { return n(x, 1) + ' M'; } } }, y1: { position: 'right', min: 0, max: 15, grid: { drawOnChartArea: false }, ticks: { callback: function (x) { return x + ' %'; } } } } } });
    $('#cuotan').textContent = 'En ' + f[0] + ' se declararon ' + n(f[3] / 1e6) + ' M€ en cuotas, ' + n(f[3] / f[2]) + ' € de media por declaración. Las declaraciones con cuota han subido un ' + n((f[2] / f0[2] - 1) * 100) + ' % desde ' + f0[0] + ' y su peso ha pasado del ' + n(f0[2] / f0[1] * 100, 1) + ' % al ' + n(f[2] / f[1] * 100, 1) + ' %. Faltan quienes no declaran, quienes no apuntan la cuota y todo el País Vasco y Navarra, que tienen su propio impuesto. Una declaración conjunta cuenta como una.';
    var TR = F.tramos.datos.map(function (x) { return [x[0], x[2] / x[1] * 100, x[2]]; });
    barras('tramo', TR, 1, COL.acc, function (t) { return n(t.parsed.x, 1) + ' % (' + n(TR[t.dataIndex][2]) + ' declaraciones)'; }, pct);
    $('#tramoa').textContent = '(' + F.tramos.anio + ')';
    $('#tramon').textContent = 'De cada 100 declaraciones de cada nivel de ingresos anuales, cuántas incluyen una cuota sindical. Las mismas limitaciones que el gráfico de al lado.';

    chartG('huelga', { data: { labels: col(H.serie, 0), datasets: [{ type: 'bar', label: 'Huelgas', data: col(H.serie, 1), backgroundColor: COL.acc, order: 2 }, { type: 'line', label: 'Días de trabajo perdidos (miles, eje derecho)', data: H.serie.map(function (x) { return x[3] / 1000; }), borderColor: COL.bad, backgroundColor: COL.bad, borderWidth: 2.5, pointRadius: 2, tension: 0, yAxisID: 'y1', order: 1 }] },
      options: { interaction: idx, plugins: { legend: leyenda, tooltip: { callbacks: { label: function (t) { return t.dataset.yAxisID === 'y1' ? n(H.serie[t.dataIndex][3]) + ' días de trabajo perdidos' : n(t.parsed.y) + ' huelgas, ' + n(H.serie[t.dataIndex][2]) + ' participantes'; } } } }, scales: { x: sinX, y: { min: 0, ticks: { callback: function (x) { return n(x); } } }, y1: { position: 'right', min: 0, grid: { drawOnChartArea: false }, ticks: { callback: function (x) { return n(x); } } } } } });
    leyendaGob('gob-huelga', H.serie[0][0], h[0], 'influyen la economía y la negociación de convenios.');
    var v1 = H.avance[h[0] + 1], v0 = H.avance[h[0]];
    $('#huelgan').textContent = (v1 ? 'De ' + v1[0].replace('-', ' a ') + ' de ' + (h[0] + 1) + ', dato provisional: ' + n(v1[1]) + ' huelgas y ' + n(v1[3]) + ' días de trabajo perdidos, frente a ' + n(v0[1]) + ' y ' + n(v0[3]) + ' en los mismos meses de ' + h[0] + '. ' : '') + 'La estadística oficial deja fuera las huelgas generales: no están las del 29 de septiembre de 2010, el 29 de marzo de 2012 y el 14 de noviembre de 2012. Incluye los pocos cierres decididos por la empresa.';

    var jor = function (x) { return n(x / 1000) + ' mil'; }, ejeJ = { min: 0, ticks: { maxTicksLimit: 6, callback: jor } }, txtJ = function (X) { return function (t) { var x = X[t.dataIndex]; return [n(x[3]) + ' días perdidos', n(x[1]) + ' huelgas, ' + n(x[2]) + ' participantes']; }; };
    var X1 = ord(H.sectores, 3).filter(function (x) { return x[3]; }), X2 = ord(H.comunidades, 3).filter(function (x) { return x[3]; });
    barras('sect', X1, 3, COL.acc, txtJ(X1), ejeJ); barras('ccaa', X2, 3, COL.acc, txtJ(X2), ejeJ);
    document.querySelectorAll('.anioh').forEach(function (e) { e.textContent = '(' + h[0] + ')'; });
    $('#sectn').textContent = 'Días de trabajo perdidos. Por convocante: ' + H.ambito.slice().reverse().map(function (x) { return x[0].toLowerCase() + ', ' + n(x[3] / h[3] * 100) + ' %'; }).join('; ') + '. Por motivo: ' + H.motivos.map(function (x) { return x[0].toLowerCase() + ', ' + n(x[3] / h[3] * 100) + ' %'; }).join('; ') + '.';
    $('#ccaan').textContent = 'Días de trabajo perdidos, sin descontar que unas comunidades tienen más trabajadores que otras. Una huelga que afecta a varias cuenta en cada una de ellas, pero sus días se reparten.';

    var P = {}; D.ipc.forEach(function (x) { P[x[0]] = x[1]; });
    var CI = C.serie.filter(function (x) { return P[x[0]] != null; }), ac = function (g) { return (CI.reduce(function (t, x) { return t * (1 + g(x) / 100); }, 1) - 1) * 100; }, sal = ac(function (x) { return x[4]; }), pre = ac(function (x) { return P[x[0]]; });
    chart('conv', { data: { labels: col(CI, 0), datasets: [{ type: 'bar', label: 'Subida salarial de los convenios', data: col(CI, 4), backgroundColor: COL.acc, order: 2 }, { type: 'line', label: 'Inflación media del año', data: CI.map(function (x) { return P[x[0]]; }), borderColor: COL.bad, backgroundColor: COL.bad, borderWidth: 2.5, pointRadius: 2, tension: 0, order: 1 }] },
      options: { interaction: idx, plugins: { legend: leyenda, tooltip: { callbacks: { label: function (t) { return t.dataset.label + ': ' + n(t.parsed.y, 1) + ' %'; } } } }, scales: { x: sinX, y: { ticks: { callback: function (x) { return n(x) + ' %'; } } } } } });
    $('#convn').textContent = 'Desde ' + CI[0][0] + ', los convenios han subido los salarios un ' + n(sal, 1) + ' % acumulado y los precios un ' + n(pre, 1) + ' %. Subida media, con las revisiones por inflación.' + (C.avance ? ' En los registrados hasta ' + MESES[C.avance[1] - 1] + ' de ' + C.avance[0] + ' es del ' + n(C.avance[4], 1) + ' %.' : '');
    chart('cubre', { type: 'bar', data: { labels: C.serie.map(function (x) { return x[0]; }), datasets: [{ label: 'Trabajadores', data: C.serie.map(function (x) { return x[2] / 1e6; }), backgroundColor: COL.blue }] },
      options: { plugins: { legend: { display: false }, tooltip: { callbacks: { label: function (t) { var x = C.serie[t.dataIndex]; return n(x[2] / 1e6, 1) + ' millones de trabajadores, ' + n(x[1]) + ' convenios'; } } } }, scales: { x: sinX, y: { min: 0, ticks: { callback: function (x) { return n(x) + ' M'; } } } } } });
    $('#cubren').textContent = 'Trabajadores con un convenio que fija su salario de ese año: ' + n(cu[2] / 1e6, 1) + ' millones en ' + cu[0] + (cu[5] ? ', dato provisional' : '') + '. El convenio se aplica a todos, afiliados o no. No están los convenios que siguen en vigor sin pactar una subida para ese año.';

    $('#tby').innerHTML = H.serie.slice().reverse().map(function (x) {
      var g = gobEn(x[0]), y = S.serie.filter(function (z) { return z[0] === x[0]; })[0];
      return '<tr><td>' + x[0] + '</td><td>' + (g ? '<span class="pill" style="color:' + g.color + ';border-color:' + g.color + '">' + esc(gobTxt(x[0])) + '</span>' : '–') + '</td><td>' + (y ? n(y[1] / 1e6, 1) + ' M€' : 'sin dato') + '</td><td>' + n(x[1]) + '</td><td>' + n(x[2]) + '</td><td>' + n(x[3]) + '</td></tr>';
    }).join('');
    $('#tbo').innerHTML = [['Subvención anual según delegados', s[3], s[2], s[1]]].concat(S.otras).map(function (x) { return '<tr><td style="white-space:normal;min-width:200px"><a href="https://www.infosubvenciones.es/bdnstrans/GE/es/convocatorias/' + x[2] + '">' + esc(x[0]) + '</a></td><td>' + n(x[3]) + ' €</td><td>' + dia(x[1]) + '</td></tr>'; }).join('');
    $('#fbd').textContent = dia(new Date(D.generado).toLocaleDateString('sv-SE'));
  }

  function educacion(D) {
    GOB = D.gobiernos; base();
    var n = function (v, d) { return v == null ? '–' : Number(v).toLocaleString('es-ES', { minimumFractionDigits: d || 0, maximumFractionDigits: d || 0, useGrouping: 'always' }); };
    var col = function (s, k) { return s.map(function (x) { return x[k]; }); }, ult = function (s) { return s[s.length - 1]; }, p1 = function (v) { return v == null ? 'sin dato' : n(v, 1) + ' %'; };
    var idx = { mode: 'index', intersect: false }, sinX = { grid: { display: false } }, pct = { min: 0, ticks: { callback: function (x) { return n(x) + ' %'; } } }, enPct = { callbacks: { label: function (t) { return t.dataset.label + ': ' + p1(t.parsed.y); } } };
    var L = function (label, data, c, raya) { return { label: label, data: data, borderColor: c, backgroundColor: c, borderWidth: raya ? 2 : 2.5, borderDash: raya ? [6, 4] : [], pointRadius: raya ? 0 : 2, tension: 0, spanGaps: true }; };
    var lineas = function (id, anios, ds, rup) { return (rup ? chartG : chart)(id, { type: 'line', data: { labels: anios, datasets: ds }, options: { interaction: idx, plugins: { legend: leyenda, tooltip: enPct, rupt: { anios: rup || [], texto: innerWidth < 700 ? ' ' : '' } }, scales: { x: sinX, y: pct } } }); };
    var A = D.abandono.serie, a = ult(A), a0 = A[0], V = D.nivel.serie, v = ult(V), J = D.paro_juvenil.serie, j = ult(J), N = D.ninis.serie, ni = ult(N), Q = D.paro_estudios.serie, q = ult(Q), G = D.gasto.serie, g = ult(G), U = D.alumnado, P = D.pisa, pe = ult(P.espana), pu = ult(P.ue), curso = function (y) { return (y - 1) + '-' + y; };

    $('#fecha').textContent = 'Jóvenes: ' + a[0] + ' · Alumnado: curso ' + curso(U.curso);
    kpis([['Abandono escolar', p1(a[1]), 'de 18 a 24 años, ' + a[0] + '; UE, ' + p1(a[2])],
          ['Estudios superiores', p1(v[3]), 'de 25 a 34 años, ' + v[0]],
          ['Paro juvenil', p1(j[1]), 'menores de 25 años, ' + j[0] + '; UE, ' + p1(j[2])],
          ['Alumnado', n(U.total / 1e6, 2) + ' M', 'curso ' + curso(U.curso) + ', de infantil a doctorado'],
          ['Gasto público', n(g[2], 1) + ' % del PIB', n(g[1]) + ' M€ en ' + g[0]]]);

    lineas('aban', col(A, 0), [L('España', col(A, 1), COL.acc), L('Hombres, España', col(A, 3), COL.blue), L('Mujeres, España', col(A, 5), '#f472b6'), L('Unión Europea', col(A, 2), '#e2e8f0', 1)], D.abandono.rupturas);
    leyendaGob('gob-aban', a0[0], a[0], 'las competencias educativas son de las comunidades y también influye la economía.');
    $('#abann').textContent = 'Jóvenes de 18 a 24 años que tienen como mucho la ESO y no siguen estudiando ni formándose. En ' + a[0] + ' es el ' + p1(a[3]) + ' de los hombres y el ' + p1(a[5]) + ' de las mujeres. Las líneas verticales marcan cambios en la forma de medirlo: las cifras de antes y de después no son del todo comparables.';

    var F = D.comunidades, IND = ['Abandono escolar', 'Estudios superiores', 'Paro juvenil', 'Ni estudian ni trabajan'];
    var DEF = ['Jóvenes de 18 a 24 años que tienen como mucho la ESO y no siguen formándose', 'Jóvenes de 25 a 34 años con FP superior o estudios universitarios', 'Menores de 25 años sin trabajo que lo buscan, sobre el total de los que trabajan o buscan trabajo', 'Jóvenes de 15 a 29 años que ni trabajan ni se forman'];
    tabs('modo', IND.map(function (x, i) { return [i + 1, x]; }), function (k) {
      var X = F.datos.filter(function (x) { return x[k] != null; }).sort(function (x, y) { return y[k] - x[k]; }), du = F.poco_fiables[k - 1], falta = F.datos.filter(function (x) { return x[k] == null; }).map(function (x) { return x[0]; });
      chart('ccaa', { type: 'bar', data: { labels: X.map(function (x) { return x[0] + (du.indexOf(x[0]) >= 0 ? ' *' : ''); }), datasets: [{ data: col(X, k), backgroundColor: X.map(function (x) { return x[0] === 'España' ? COL.blue : COL.acc; }) }] },
        options: { indexAxis: 'y', plugins: { legend: { display: false }, tooltip: { callbacks: { label: function (t) { return p1(t.parsed.x); } } } }, scales: { x: pct, y: { grid: { display: false }, ticks: { autoSkip: false, font: { size: 10 } } } } } });
      $('#ccaan').textContent = DEF[k - 1] + ', ' + F.fechas[k - 1] + '.' + (du.length ? ' * Dato poco fiable: la encuesta entrevista allí a pocos jóvenes.' : '') + (falta.length ? ' Sin dato de ' + falta.join(' y ') + '.' : '');
    });

    lineas('pisa', col(P.espana, 0), [L('Matemáticas', col(P.espana, 1), COL.acc), L('Lectura', col(P.espana, 2), COL.blue), L('Ciencias', col(P.espana, 3), COL.ok)]);
    var peor = P.campos.slice(1).filter(function (m, i) { return P.espana.every(function (x) { return x[i + 1] == null || x[i + 1] <= pe[i + 1]; }); });
    $('#pisan').textContent = 'Alumnos de 15 años que no llegan al nivel básico (nivel 2) en las pruebas PISA de la OCDE.' + (peor.length === 3 ? ' En las tres materias, el porcentaje de ' + pe[0] + ' es el más alto de la serie.' : '') + ' Falta la lectura de 2018: la OCDE no la dio por comparable.';
    chart('pisau', { type: 'bar', data: { labels: P.campos.slice(1), datasets: [{ label: 'España', data: pe.slice(1), backgroundColor: COL.acc }, { label: 'Unión Europea', data: pu.slice(1), backgroundColor: COL.blue }] },
      options: { interaction: idx, plugins: { legend: leyenda, tooltip: enPct }, scales: { x: sinX, y: pct } } });
    $('#pisaa').textContent = '(' + pe[0] + ')';
    $('#pisaun').textContent = 'Alumnos de 15 años por debajo del nivel básico. Cuanto más baja la barra, mejor.';

    var NV = D.nivel.campos.slice(1), NC = [COL.bad, COL.acc, COL.ok];
    chart('nivel', { type: 'bar', data: { labels: col(V, 0), datasets: NV.map(function (x, i) { return { label: x, data: col(V, i + 1), backgroundColor: NC[i] }; }) },
      options: { interaction: idx, plugins: { legend: leyenda, tooltip: enPct }, scales: { x: { stacked: true, grid: { display: false } }, y: { stacked: true, min: 0, max: 100, ticks: pct.ticks } } } });
    $('#niveln').textContent = 'Estudios terminados por los jóvenes de 25 a 34 años. Desde ' + V[0][0] + ', los que se quedan en la ESO o menos han pasado del ' + p1(V[0][1]) + ' al ' + p1(v[1]) + '.';
    lineas('paro', col(Q, 0), NV.map(function (x, i) { return L(x, col(Q, i + 1), NC[i]); }));
    $('#paron').textContent = 'Tasa de paro de 25 a 64 años. En ' + q[0] + ', la de quienes tienen como mucho la ESO era ' + n(q[1] / q[3], 1) + ' veces la de quienes tienen estudios superiores.';

    lineas('joven', col(J, 0), [L('España', col(J, 1), COL.acc), L('Unión Europea', col(J, 2), COL.blue, 1)], []);
    leyendaGob('gob-joven', J[0][0], j[0], 'el paro depende sobre todo de la economía.');
    var mx = J.slice().sort(function (x, y) { return y[1] - x[1]; })[0];
    $('#jovenn').textContent = 'Menores de 25 años sin trabajo que lo buscan, sobre los que trabajan o buscan trabajo: no cuenta a los que solo estudian. El máximo fue el ' + p1(mx[1]) + ' de ' + mx[0] + '.';
    lineas('nini', col(N, 0), [L('España', col(N, 1), COL.acc), L('Unión Europea', col(N, 2), COL.blue, 1)]);
    $('#ninin').textContent = 'Jóvenes de 15 a 29 años que ni trabajan ni se forman, busquen trabajo o no: ' + p1(ni[1]) + ' en España y ' + p1(ni[2]) + ' en la UE en ' + ni[0] + '.' + (D.ninis.rupturas.indexOf(2021) >= 0 ? ' En 2021 cambió la forma de medirlo.' : '');

    $('#tn').innerHTML = U.niveles.concat([['Total', U.total, U.niveles.reduce(function (t, x) { return t + x[2]; }, 0), U.niveles.reduce(function (t, x) { return t + x[3]; }, 0)]]).map(function (x, i) {
      var d = (x[1] / x[3] - 1) * 100, b = i === U.niveles.length ? ['<b>', '</b>'] : ['', ''];
      return '<tr><td style="white-space:normal;min-width:150px">' + b[0] + esc(x[0]) + b[1] + '</td><td>' + n(x[1]) + '</td><td>' + p1(x[2] / x[1] * 100) + '</td><td>' + p1(100 - x[2] / x[1] * 100) + '</td><td class="' + cls(d) + '">' + (d > 0 ? '+' : '') + n(d, 1) + ' %</td></tr>';
    }).join('');
    $('#tnh').textContent = 'Desde ' + curso(U.curso - 5); $('#tna').textContent = '(' + curso(U.curso) + ')';
    $('#tnn').textContent = 'Los centros concertados cuentan como privados. Eurostat agrupa los estudios para poder comparar países: el bachillerato y la FP media incluyen también idiomas, enseñanzas artísticas y cursos de adultos equivalentes.';
    var mil = { stacked: true, min: 0, ticks: { callback: function (x) { return n(x, 1) + ' M'; } } }, apil = function (id, S, noms, cs) {
      chart(id, { type: 'bar', data: { labels: S.map(function (x) { return curso(x[0]); }), datasets: noms.map(function (m, i) { return { label: m, data: S.map(function (x) { return x[i + 1] / 1e6; }), backgroundColor: cs[i] }; }) },
        options: { interaction: idx, plugins: { legend: leyenda, tooltip: { callbacks: { label: function (t) { return t.dataset.label + ': ' + n(S[t.dataIndex][t.datasetIndex + 1]); } } } }, scales: { x: { stacked: true, grid: { display: false } }, y: mil } } });
    };
    var W = U.universidad, w = ult(W), w0 = W[0], fp = ult(U.fp), f0 = U.fp[0], pr = function (x) { return x[2] / (x[1] + x[2]) * 100; }, fpr = function (x) { return x[3] / (x[1] + x[2]) * 100; };
    apil('fp', U.fp, ['FP básica, media y similares', 'FP superior y similares'], [COL.acc, COL.blue]);
    $('#fpn').textContent = 'El alumnado ha crecido un ' + n(((fp[1] + fp[2]) / (f0[1] + f0[2]) - 1) * 100) + ' % desde ' + curso(f0[0]) + '. El que estudia en centros privados o concertados ha pasado del ' + p1(fpr(f0)) + ' al ' + p1(fpr(fp)) + '.';
    apil('uni', W, ['Pública', 'Privada'], [COL.acc, '#a78bfa']);
    $('#unin').textContent = 'Grados, másteres y doctorados. La privada ha pasado del ' + p1(pr(w0)) + ' al ' + p1(pr(w)) + ' del alumnado desde ' + curso(w0[0]) + '.';

    chartG('gasto', { data: { labels: col(G, 0), datasets: [{ type: 'bar', label: 'Gasto (miles de millones de €)', data: G.map(function (x) { return x[1] / 1000; }), backgroundColor: COL.acc, order: 2 }, { type: 'line', label: '% del PIB (eje derecho)', data: col(G, 2), borderColor: '#e2e8f0', backgroundColor: '#e2e8f0', borderWidth: 2, pointRadius: 2, tension: 0, yAxisID: 'y1', order: 1 }] },
      options: { interaction: idx, plugins: { legend: leyenda, tooltip: { callbacks: { label: function (t) { return t.dataset.yAxisID === 'y1' ? p1(t.parsed.y) + ' del PIB' : n(G[t.dataIndex][1]) + ' M€'; } } } }, scales: { x: sinX, y: { min: 0, ticks: { callback: function (x) { return n(x); } } }, y1: { position: 'right', min: 0, max: 6, grid: { drawOnChartArea: false }, ticks: { callback: function (x) { return x + ' %'; } } } } } });
    leyendaGob('gob-gasto', G[0][0], g[0], 'la mayor parte la deciden las comunidades autónomas.');
    $('#gaston').textContent = 'Gasto de todas las administraciones, sin descontar la inflación. No incluye lo que pagan las familias. El porcentaje sube también cuando cae la economía, como en 2009 y 2020.';

    var X = D.paises;
    $('#tph').innerHTML = '<th>País</th>' + ['Abandono escolar', 'Estudios superiores', 'Ni estudian ni trabajan', 'Paro juvenil', 'Trabajo por debajo de sus estudios', 'Sin nivel básico en matemáticas', 'Gasto (% del PIB)'].map(function (x, i) { return '<th style="white-space:normal;min-width:88px">' + x + ' <small>' + X.fechas[i] + '</small></th>'; }).join('');
    $('#tp').innerHTML = X.datos.map(function (x) { return '<tr' + (x[0] === 'España' ? ' style="color:var(--acc)"' : '') + '><td>' + esc(x[0]) + '</td>' + x.slice(1).map(function (y) { return '<td>' + p1(y) + '</td>'; }).join('') + '</tr>'; }).join('');
    $('#tpn').textContent = '«Trabajo por debajo de sus estudios»: de los ocupados de 20 a 64 años con estudios superiores, los que tienen un puesto que no los exige.';
    $('#fbd').textContent = fecha(D.generado);
  }

  function territorios(D, geo) {
    base();
    var n = function (v, d) { return v == null ? '–' : Number(v).toLocaleString('es-ES', { minimumFractionDigits: d || 0, maximumFractionDigits: d || 0, useGrouping: 'always' }); };
    var ult = function (s) { return s[s.length - 1]; }, corto = function (t) { return t.replace('Comunidad de ', '').replace('Región de ', ''); }, tri = function (t) { return t.slice(5) + '.º trimestre de ' + t.slice(0, 4); }, mas = function (v, d) { return (v > 0 ? '+' : '') + n(v, d); };
    var idx = { mode: 'index', intersect: false }, sinX = { grid: { display: false } }, ejeY = { grid: { display: false }, ticks: { autoSkip: false, font: { size: 10 } } };
    var A = D.anios, T = D.total, C = D.ccaa, M = ' M€', cu = ult(T.cuentas), de = ult(T.deuda), FO = D.campos.financiacion.slice(2).map(function (x) { return x.charAt(0).toUpperCase() + x.slice(1); });
    var def = function (c) { var x = ult(c.cuentas); return x[3] / x[4] * 100; }, neto = function (f) { return f[2] + f[3] + f[4] + f[5]; }, por = function (g) { return C.slice().sort(function (a, b) { return g(b) - g(a); }); };
    var rico = por(function (c) { return c.pib_hab; });

    $('#fecha').textContent = 'Cuentas: ' + A.cuentas + ' · Deuda: ' + tri(A.deuda);
    kpis([['Gasto de las comunidades', n(cu[2] / 1000) + ' mil' + M, A.cuentas + ', ' + n(T.gasto_hab) + ' € por habitante'],
          [cu[3] < 0 ? 'Déficit' : 'Superávit', n(Math.abs(def(T)), 1) + ' % del PIB', n(Math.abs(cu[3])) + M + ' en ' + A.cuentas],
          ['Deuda', n(de[1] / 1000) + ' mil' + M, n(de[2], 1) + ' % del PIB, ' + tri(de[0])],
          ['Más PIB por habitante', corto(rico[0].n), n(rico[0].pib_hab) + ' € en ' + A.pib],
          ['Menos PIB por habitante', corto(rico[16].n), n(rico[16].pib_hab) + ' € en ' + A.pib]]);

    /* Detalle de la comunidad elegida */
    var sel = $('#ccaasel');
    sel.innerHTML = C.slice().sort(function (a, b) { return corto(a.n).localeCompare(corto(b.n), 'es'); }).map(function (c) { return '<option>' + esc(c.n) + '</option>'; }).join('');
    function elige(nombre) {
      var c = C.filter(function (x) { return x.n === nombre; })[0]; if (!c) return;  // Ceuta y Melilla no están en estas cuentas
      sel.value = nombre;
      var x = ult(c.cuentas), d = ult(c.deuda), f = c.financiacion && ult(c.financiacion), anios = c.cuentas.map(function (y) { return y[0]; });
      $('#det').innerHTML = '<dl>' + [['Población, ' + A.poblacion, n(c.poblacion)], ['PIB por habitante, ' + A.pib, n(c.pib_hab) + ' €'], ['Media de la UE = 100', n(c.pib_ue)], ['Renta por habitante, ' + A.renta, n(c.renta_hab) + ' €'],
        ['Ingresos, ' + A.cuentas, n(x[1]) + M], ['Gasto, ' + A.cuentas, n(x[2]) + M], ['Gasto por habitante', n(c.gasto_hab) + ' €'], ['Saldo', mas(x[3]) + M, x[3]], ['Saldo, % del PIB', mas(def(c), 1) + ' %', x[3]],
        ['Fondos de financiación, ' + A.financiacion, f ? mas(neto(f)) + M : 'régimen foral', f ? neto(f) : 0], ['Deuda', n(d[1]) + M], ['Deuda, % del PIB', n(d[2], 1) + ' %'], ['Deuda por habitante', n(c.deuda_hab) + ' €']]
        .map(function (r) { return '<dt>' + r[0] + '</dt><dd' + (r[2] ? ' class="' + cls(r[2]) + '"' : '') + '>' + r[1] + '</dd>'; }).join('') + '</dl>';
      document.querySelectorAll('.nomc').forEach(function (e) { e.textContent = '(' + corto(c.n) + ')'; });
      chart('cta', { type: 'bar', data: { labels: anios, datasets: [{ label: 'Ingresos', data: c.cuentas.map(function (y) { return y[1] / 1000; }), backgroundColor: COL.ok }, { label: 'Gasto', data: c.cuentas.map(function (y) { return y[2] / 1000; }), backgroundColor: COL.bad }] },
        options: { interaction: idx, plugins: { legend: leyenda, tooltip: { callbacks: { label: function (t) { return t.dataset.label + ': ' + n(c.cuentas[t.dataIndex][t.datasetIndex + 1]) + M; }, footer: function (t) { return 'Saldo: ' + mas(c.cuentas[t[0].dataIndex][3]) + M; } } } }, scales: { x: sinX, y: { min: 0, title: { display: true, text: 'miles de millones de €' } } } } });
      chart('deu', { type: 'line', data: { labels: c.deuda.map(function (y) { return y[0].slice(5) === '4' ? y[0].slice(0, 4) : y[0].slice(5) + 'T ' + y[0].slice(0, 4); }), datasets: [{ label: corto(c.n), data: c.deuda.map(function (y) { return y[2]; }), borderColor: COL.acc, backgroundColor: COL.acc, borderWidth: 2.5, pointRadius: 2 }, { label: 'Conjunto de comunidades', data: T.deuda.map(function (y) { return y[2]; }), borderColor: COL.blue, backgroundColor: COL.blue, borderWidth: 2, borderDash: [6, 4], pointRadius: 0 }] },
        options: { interaction: idx, plugins: { legend: leyenda, tooltip: { callbacks: { label: function (t) { return t.dataset.label + ': ' + n(t.parsed.y, 1) + ' % del PIB (' + n((t.datasetIndex ? T : c).deuda[t.dataIndex][1]) + M + ')'; } } } }, scales: { x: { grid: { display: false }, ticks: { maxTicksLimit: 12 } }, y: { min: 0, ticks: { callback: function (v) { return n(v) + ' %'; } } } } } });
      [['ing', D.campos.ingresos, c.ingresos], ['gas', D.campos.gastos, c.gastos]].forEach(function (g) {
        var s = g[2].reduce(function (a, b) { return a + b; }, 0);
        chart(g[0], { type: 'doughnut', data: { labels: g[1], datasets: [{ data: g[2], backgroundColor: [COL.acc, COL.blue, COL.ok, '#a78bfa', '#fb923c', COL.bad, COL.mut], borderColor: '#0d1322' }] }, options: { plugins: { legend: leyenda, tooltip: { callbacks: { label: function (t) { return t.label + ': ' + n(t.parsed) + M + ' (' + n(t.parsed / s * 100, 1) + ' %)'; } } } } } });
      });
      $('#ingn').textContent = c.n === 'País Vasco' ? 'En el País Vasco los impuestos los cobran las diputaciones forales, que pasan parte al Gobierno vasco: por eso aparecen como transferencias.' : c.n === 'Navarra' ? 'Navarra cobra casi todos los impuestos y paga al Estado una aportación por los servicios comunes, incluida en su gasto.' : 'Las transferencias llegan sobre todo del Estado. «Impuestos» son los propios y la parte del IRPF y otros que el Estado cede. La parte del IVA y de los impuestos especiales se cuenta como transferencia.';
      $('#gasn').textContent = '«Conciertos y recetas» son los servicios que la comunidad paga a otros: medicamentos, colegios concertados y sanidad concertada.' + (c.dana ? ' El gasto incluye ' + n(c.dana) + M + ' por la dana.' : '');
    }
    sel.onchange = function () { elige(sel.value); };

    var vacias = ['Ceuta', 'Melilla'].map(function (x) { return { n: x }; }), V = function (k) { return function (c) { return c[k]; }; };
    mapaCcaa(geo, C.concat(vacias), { pib: ['PIB por habitante', V('pib_hab'), ' €', 0], renta: ['Renta por habitante', V('renta_hab'), ' €', 0], gasto: ['Gasto por habitante', V('gasto_hab'), ' €', 0], fondos: ['Fondos por habitante', V('fondos_hab'), ' €', 0],
      saldo: ['Saldo, % del PIB', function (c) { return c.cuentas && def(c); }, ' %'], deuda: ['Deuda, % del PIB', function (c) { return c.deuda && ult(c.deuda)[2]; }, ' %'], deudah: ['Deuda por habitante', V('deuda_hab'), ' €', 0] }, null, elige);
    elige(rico[0].n);

    /* Quién pone y quién recibe en el sistema de financiación */
    var F = C.filter(function (c) { return c.financiacion; }), CF = [COL.acc, COL.blue, COL.ok, '#a78bfa'];
    tabs('modof', [['m', 'Millones de €'], ['h', '€ por habitante']], function (m) {
      var hab = m === 'h', k = function (c) { return hab ? c.fondos_hab / neto(ult(c.financiacion)) : 1; }, X = F.slice().sort(function (a, b) { return neto(ult(b.financiacion)) * k(b) - neto(ult(a.financiacion)) * k(a); });
      chart('fondos', { type: 'bar', data: { labels: X.map(function (c) { return corto(c.n); }), datasets: FO.map(function (f, i) { return { label: f, data: X.map(function (c) { return ult(c.financiacion)[i + 2] * k(c); }), backgroundColor: CF[i] }; }) },
        options: { indexAxis: 'y', interaction: { mode: 'index', axis: 'y', intersect: false }, plugins: { legend: leyenda, tooltip: { callbacks: { label: function (t) { return t.dataset.label + ': ' + mas(t.parsed.x) + (hab ? ' €' : M); }, footer: function (t) { var c = X[t[0].dataIndex]; return 'Resultado: ' + (hab ? mas(c.fondos_hab) + ' €' : mas(neto(ult(c.financiacion))) + M); } } } },
          scales: { x: { stacked: true, ticks: { maxTicksLimit: 7, callback: function (v) { return n(v); } } }, y: Object.assign({ stacked: true }, ejeY) } } });
    });
    var G = F.filter(function (c) { return ult(c.financiacion)[2] < 0; }).sort(function (a, b) { return ult(a.financiacion)[2] - ult(b.financiacion)[2]; }), neg = F.filter(function (c) { return neto(ult(c.financiacion)) < 0; }), lista = function (l) { return l.length > 1 ? l.slice(0, -1).join(', ') + ' y ' + l[l.length - 1] : l[0] || 'ninguna'; };
    $('#fondosa').textContent = '(' + A.financiacion + ')';
    $('#fondosn').textContent = 'A la derecha, lo que recibe cada comunidad además de sus impuestos; a la izquierda, lo que aporta. Al fondo de garantía cada una pone el 75 % de sus impuestos y se reparte según la población y las necesidades: ponen más de lo que reciben ' + lista(G.map(function (c) { return corto(c.n) + ' (' + n(-ult(c.financiacion)[2]) + M + ')'; })) + '. Contando los cuatro fondos, el resultado es negativo en ' + lista(neg.map(function (c) { return corto(c.n) + ' (' + n(neto(ult(c.financiacion))) + M + ')'; })) + '. El Estado añade dinero, por eso la suma no da cero. El País Vasco y Navarra tienen su propio sistema. No es una balanza fiscal: no cuenta las pensiones ni lo que el Estado gasta o invierte en cada comunidad.';

    /* Lo que pagan y reciben los hogares */
    var H = por(function (c) { return c.hogares[0] + c.hogares[1]; }), CH = [COL.bad, '#fb923c', COL.ok, COL.blue], NH = ['Paga: impuestos', 'Paga: cotizaciones', 'Recibe: pensiones y otras prestaciones', 'Recibe: sanidad, educación y otros servicios'];
    chart('hog', { type: 'bar', data: { labels: H.map(function (c) { return corto(c.n); }), datasets: NH.map(function (x, i) { return { label: x, data: H.map(function (c) { return c.hogares[i]; }), backgroundColor: CH[i], stack: i < 2 ? 'p' : 'r' }; }) },
      options: { indexAxis: 'y', interaction: { mode: 'index', axis: 'y', intersect: false }, plugins: { legend: leyenda, tooltip: { callbacks: { label: function (t) { return t.dataset.label + ': ' + n(t.parsed.x) + ' €'; } } } }, scales: { x: { stacked: true, ticks: { maxTicksLimit: 7, callback: function (v) { return n(v) + ' €'; } } }, y: Object.assign({ stacked: true }, ejeY) } } });
    $('#hoga').textContent = '(' + A.hogares + ')';
    $('#hogn').textContent = 'Euros por habitante. Las cotizaciones incluyen las que paga la empresa. Faltan el IVA y el resto de impuestos al consumo y los de las empresas, que también financian los servicios: por eso en casi todas se recibe más de lo que se paga. Depende sobre todo de los sueldos y del número de pensionistas.';

    var barras = function (id, g, color, txt, eje) { var X = por(g).map(function (c) { return [corto(c.n), g(c), c]; }); chart(id, { type: 'bar', data: { labels: X.map(function (x) { return x[0]; }), datasets: [{ data: X.map(function (x) { return x[1]; }), backgroundColor: X.map(color) }] }, options: { indexAxis: 'y', plugins: { legend: { display: false }, tooltip: { callbacks: { label: function (t) { return txt(X[t.dataIndex]); } } } }, scales: { x: { ticks: { maxTicksLimit: 7, callback: eje } }, y: ejeY } } }); };
    barras('sal', def, function (x) { return x[1] >= 0 ? COL.ok : COL.bad; }, function (x) { return mas(x[1], 2) + ' % del PIB (' + mas(ult(x[2].cuentas)[3]) + M + ')'; }, function (v) { return n(v, 1) + ' %'; });
    barras('dpc', function (c) { return c.deuda_hab; }, function () { return COL.acc; }, function (x) { return n(x[1]) + ' € por habitante, ' + n(ult(x[2].deuda)[2], 1) + ' % del PIB'; }, function (v) { return n(v) + ' €'; });
    $('#sala').textContent = '(' + A.cuentas + ')'; $('#dpca').textContent = '(' + tri(A.deuda) + ')';
    $('#saln').textContent = 'Ingresos menos gasto, en porcentaje del PIB de cada comunidad. En verde, superávit; en rojo, déficit. Dato provisional.';
    $('#dpcn').textContent = 'Deuda entre los habitantes a 1 de enero de ' + A.poblacion + '. Buena parte se la deben al Estado, que les presta desde 2012. No incluye la deuda de los ayuntamientos.';

    $('#tb').innerHTML = rico.concat([T]).map(function (c) {
      var x = ult(c.cuentas), f = c.financiacion && neto(ult(c.financiacion)), b = c === T ? ' style="font-weight:700"' : '';
      return '<tr' + b + '><td>' + esc(corto(c.n)) + '</td><td>' + n(c.pib_hab) + ' €</td><td>' + n(c.pib_ue) + '</td><td>' + n(c.renta_hab) + ' €</td><td>' + n(x[1]) + '</td><td>' + n(x[2]) + '</td><td class="' + cls(x[3]) + '">' + mas(x[3]) + '</td><td class="' + (c === T || f == null ? '' : cls(f)) + '">' + (f == null ? 'foral' : mas(f)) + '</td><td>' + n(ult(c.deuda)[1]) + '</td></tr>';
    }).join('');
    $('#tbn').textContent = 'De más a menos PIB por habitante (' + A.pib + '). Renta de los hogares después de impuestos, ' + A.renta + '. Cuentas de ' + A.cuentas + ', fondos de ' + A.financiacion + ' y deuda del ' + tri(A.deuda) + ', en millones de euros. En la última fila, el PIB y la renta son los de España. El total de ingresos y gasto descuenta lo que unas comunidades pagan a otras.';
    $('#fbd').textContent = fecha(D.generado);
  }

  function sedes(D, geo) {
    base();
    var n = function (v, d) { return v == null ? '–' : Number(v).toLocaleString('es-ES', { minimumFractionDigits: d || 0, maximumFractionDigits: d || 0, useGrouping: 'always' }); };
    var ult = function (s) { return s[s.length - 1]; }, corto = function (t) { return t.replace('Comunidad de ', '').replace('Región de ', ''); }, suma = function (l, k) { return l.reduce(function (a, x) { return a + (k ? x[k] : x); }, 0); }, M = ' M€', MES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'];
    var idxY = { mode: 'index', axis: 'y', intersect: false }, ejeY = { grid: { display: false }, ticks: { autoSkip: false, font: { size: 10 } } };
    var P = D.provincias, an = ult(D.anios), ES = P.ES, G = ult(ES[1]), E = D.empresas.filter(function (e) { return e.pais === 'ES'; }), F = D.fortunas.filter(function (f) { return f.pais === 'ES'; }), nomP = {};
    geo.features.forEach(function (f) { nomP[f.properties.c] = f.properties.n; });
    var mesT = MES[+D.fechas.sociedades.slice(5) - 1] + ' de ' + D.fechas.sociedades.slice(0, 4), S = D.sociedades;
    var pct = function (v, t) { return n(v / t * 100, 1) + ' %'; }, plural = function (k, s) { return n(k) + ' ' + s + (k === 1 ? '' : 's'); };

    /* Municipios y comunidades con sedes */
    var mun = {}, com = {};
    E.forEach(function (e) { var m = mun[e.municipio] = mun[e.municipio] || { n: e.municipio, s: e, e: [], f: [] }; m.e.push(e); var c = com[e.ccaa] = com[e.ccaa] || { n: e.ccaa, k: 0, fact: 0 }; c.k++; c.fact += e.fact; });
    F.forEach(function (f) { var m = mun[f.municipio] = mun[f.municipio] || { n: f.municipio, s: f, e: [], f: [] }; m.f.push(f); });
    var L1 = Object.keys(mun).map(function (k) { return mun[k]; }).sort(function (a, b) { return b.e.length - a.e.length || suma(b.e, 'fact') - suma(a.e, 'fact'); }), CC = Object.keys(com).map(function (k) { return com[k]; });

    $('#fecha').textContent = 'Sedes: ' + fecha(D.generado) + ' · Empresas: 1 de enero de ' + an;
    kpis([['Sedes en la Comunidad de Madrid', com['Comunidad de Madrid'].k + ' de ' + D.empresas.length, 'del ranking de grandes empresas'],
          ['Municipios con alguna sede', n(L1.filter(function (m) { return m.e.length; }).length), 'el primero, ' + L1[0].n + ', con ' + L1[0].e.length],
          ['Empresas con 250 empleados o más', n(G), 'en España, 1 de enero de ' + an],
          ['De ellas, en Madrid', pct(ult(P['28'][1]), G), 'y en Barcelona, ' + pct(ult(P['08'][1]), G)],
          ['Sociedades creadas en 12 meses', n(S.ES[0]), n(S.ES[1]) + ' disueltas, hasta ' + mesT]]);

    /* Mapa: provincias según sus empresas y, encima, las sedes */
    var map = L.map('mapa', { attributionControl: false, zoomSnap: .25, minZoom: 4.5, scrollWheelZoom: false }), max = Math.max.apply(null, Object.keys(P).filter(function (p) { return p !== 'ES'; }).map(function (p) { return ult(P[p][1]); }));
    var capa = L.geoJSON(geo, { style: function (f) { return { fillColor: '#34d399', fillOpacity: .04 + .56 * Math.log(1 + ult(P[f.properties.c][1])) / Math.log(1 + max), color: '#33456b', weight: .7 }; },
      onEachFeature: function (f, l) { var p = P[f.properties.c]; l.bindTooltip('<b>' + esc(f.properties.n) + '</b><br>' + plural(ult(p[1]), 'empresa') + ' con 250 empleados o más<br>' + n(ult(p[0])) + ' empresas en total', { sticky: true, className: 'tip' }); } }).addTo(map);
    var ajusta = function () { map.invalidateSize(); map.fitBounds(capa.getBounds(), { padding: [10, 10] }); }; ajusta(); setTimeout(ajusta, 200); window.addEventListener('resize', ajusta);
    var caja = geo.canarias_caja; L.rectangle(caja, { color: '#2a3858', weight: 1, fill: false, dashArray: '4 4', interactive: false }).addTo(map);
    var cE = L.layerGroup(), cF = L.layerGroup();
    L1.slice().sort(function (a, b) { return suma(b.e, 'fact') - suma(a.e, 'fact'); }).forEach(function (m) {
      var pop = '<b>' + esc(m.n) + '</b>' + (m.e.length ? '<br>' + m.e.map(function (e) { return esc(e.n) + ' · ' + n(e.fact) + M; }).join('<br>') : '') + (m.f.length ? '<br><b>Patrimonios en bolsa</b><br>' + m.f.map(function (f) { return esc(f.n) + ' · ' + n(f.total) + M + ' (' + esc(f.via) + ')'; }).join('<br>') : '');
      var pon = function (g, r, col, lat, lon, t) { L.circleMarker([lat, lon], { radius: r, color: '#0d1322', weight: 1, fillColor: col, fillOpacity: .85 }).bindPopup(pop, { maxHeight: 220, maxWidth: Math.min(300, map.getSize().x - 100), autoPanPaddingTopLeft: [48, 12], autoPanPaddingBottomRight: [12, 12] }).bindTooltip('<b>' + esc(m.n) + '</b><br>' + t + '<br>Pulsa para ver la lista', { className: 'tip' }).addTo(g); };
      if (m.e.length) pon(cE, 4 + Math.sqrt(suma(m.e, 'fact')) / 40, COL.acc, m.s.lat, m.s.lon, plural(m.e.length, 'empresa') + ', ' + n(suma(m.e, 'fact')) + M);
      if (m.f.length) pon(cF, 4 + Math.sqrt(suma(m.f, 'total')) / 25, COL.blue, m.s.lat - .18, m.s.lon + .2, plural(m.f.length, 'patrimonio') + ', ' + n(suma(m.f, 'total')) + M);
    });
    tabs('capas', [['e', 'Empresas'], ['f', 'Patrimonios'], ['a', 'Ambos'], ['n', 'Solo provincias']], function (v) { [[cE, 'ea'], [cF, 'fa']].forEach(function (c) { if (c[1].indexOf(v) >= 0) c[0].addTo(map); else map.removeLayer(c[0]); }); });

    tabs('modoc', [['k', 'Sedes'], ['fact', 'Facturación']], function (k) {
      var X = CC.slice().sort(function (a, b) { return b[k] - a[k]; }), t = suma(CC, k);
      chart('ccaa', { type: 'bar', data: { labels: X.map(function (c) { return corto(c.n); }), datasets: [{ data: X.map(function (c) { return k === 'k' ? c.k : c.fact / 1000; }), backgroundColor: COL.acc }] },
        options: { indexAxis: 'y', plugins: { legend: { display: false }, tooltip: { callbacks: { label: function (i) { var c = X[i.dataIndex]; return [plural(c.k, 'sede'), n(c.fact) + M, pct(c[k], t) + ' del total']; } } } }, scales: { x: { title: { display: true, text: k === 'k' ? 'número de sedes' : 'miles de millones de €' }, ticks: { precision: 0, maxTicksLimit: 6 } }, y: ejeY } } });
    });
    $('#muni').innerHTML = L1.filter(function (m) { return m.e.length; }).slice(0, 8).map(function (m) { return '<li><span>' + esc(m.n) + '</span><span>' + plural(m.e.length, 'sede') + ' · ' + n(suma(m.e, 'fact')) + M + '</span></li>'; }).join('');

    /* Todas las empresas grandes, no solo el ranking (INE) */
    var pr = Object.keys(P).filter(function (p) { return p !== 'ES'; }).sort(function (a, b) { return ult(P[b][1]) - ult(P[a][1]); }), T15 = pr.slice(0, 15);
    chart('grandes', { type: 'bar', data: { labels: T15.map(function (p) { return nomP[p]; }), datasets: [{ data: T15.map(function (p) { return ult(P[p][1]); }), backgroundColor: COL.ok }] },
      options: { indexAxis: 'y', plugins: { legend: { display: false }, tooltip: { callbacks: { label: function (i) { var p = P[T15[i.dataIndex]]; return [n(ult(p[1])) + ' empresas, ' + pct(ult(p[1]), G) + ' de España', 'En ' + D.anios[0] + ': ' + n(p[1][0])]; } } } }, scales: { x: { ticks: { maxTicksLimit: 6, callback: function (v) { return n(v); } } }, y: ejeY } } });
    $('#grandesa').textContent = '(' + an + ')';
    var otras = pr.slice(5), SER = pr.slice(0, 5).map(function (p) { return [nomP[p], P[p][1]]; }).concat([['Otras ' + otras.length + ' provincias', D.anios.map(function (_, i) { return suma(otras.map(function (p) { return P[p][1][i]; })); })]]), CS = [COL.acc, COL.blue, COL.ok, '#a78bfa', '#fb923c', COL.mut];
    chart('peso', { type: 'bar', data: { labels: D.anios, datasets: SER.map(function (s, i) { return { label: s[0], data: s[1].map(function (v, j) { return v / ES[1][j] * 100; }), backgroundColor: CS[i] }; }) },
      options: { interaction: { mode: 'index', intersect: false }, plugins: { legend: leyenda, tooltip: { callbacks: { label: function (t) { return t.dataset.label + ': ' + n(t.parsed.y, 1) + ' % (' + n(SER[t.datasetIndex][1][t.dataIndex]) + ')'; } } } }, scales: { x: { stacked: true, grid: { display: false } }, y: { stacked: true, max: 100, ticks: { callback: function (v) { return n(v) + ' %'; } } } } } });
    $('#peson').textContent = 'Reparto de las empresas con 250 empleados o más. Eran ' + n(ES[1][0]) + ' en ' + D.anios[0] + ' y son ' + n(G) + ' en ' + an + '.';

    var CS2 = Object.keys(D.ccaa).filter(function (c) { return c !== 'Ceuta' && c !== 'Melilla'; }).sort(function (a, b) { return S[b][0] - S[a][0]; });
    chart('soc', { type: 'bar', data: { labels: CS2.map(corto), datasets: [{ label: 'Creadas', data: CS2.map(function (c) { return S[c][0]; }), backgroundColor: COL.ok }, { label: 'Disueltas', data: CS2.map(function (c) { return S[c][1]; }), backgroundColor: COL.bad }] },
      options: { indexAxis: 'y', interaction: idxY, plugins: { legend: leyenda, tooltip: { callbacks: { label: function (t) { return t.dataset.label + ': ' + n(t.parsed.x) + ' (un año antes, ' + n(S[CS2[t.dataIndex]][t.datasetIndex + 2]) + ')'; }, footer: function (t) { var s = S[CS2[t[0].dataIndex]]; return 'Por cada disuelta se crean ' + n(s[0] / s[1], 1); } } } }, scales: { x: { ticks: { maxTicksLimit: 7, callback: function (v) { return n(v); } } }, y: ejeY } } });
    $('#soca').textContent = '(12 meses hasta ' + mesT + ')';
    $('#socn').textContent = 'Sociedades mercantiles inscritas en el Registro Mercantil, de cualquier tamaño. En España se crearon ' + n(S.ES[0]) + ' y se disolvieron ' + n(S.ES[1]) + '; un año antes, ' + n(S.ES[2]) + ' y ' + n(S.ES[3]) + '. No incluye a los autónomos ni los traslados de sede.';

    $('#te').innerHTML = D.empresas.map(function (e) {
      var sede = e.pais === 'ES' ? esc(e.municipio) : e.pais ? esc(e.municipio === 'Amsterdam' ? 'Ámsterdam' : e.municipio) + ' (fuera de España)' : 'sin registro';
      return '<tr><td>' + esc(e.n) + '</td><td>' + sede + '</td><td>' + (e.ccaa ? esc(corto(e.ccaa)) : '–') + '</td><td>' + n(e.fact) + '</td><td>' + n(e.empleados) + '</td><td>' + (e.lei ? '<a href="https://search.gleif.org/#/record/' + e.lei + '" rel="noopener">' + e.registro.split('-').reverse().join('/') + '</a>' + (e.vigente ? '' : '*') : '–') + '</td></tr>';
    }).join('');
    var ver = D.empresas.filter(function (e) { return e.lei && !e.vigente; }).map(function (e) { return e.n; }), nolei = D.empresas.filter(function (e) { return !e.lei; }).map(function (e) { return e.n; });
    $('#ten').textContent = 'Domicilio social y fecha en que se actualizó su registro. La facturación, en millones de euros, es la de todo el grupo en el mundo, no la que hace en ese municipio.' + (ver.length ? ' * Registro sin renovar: el domicilio puede haber cambiado (' + ver.join(', ') + ').' : '') + (nolei.length ? ' No está en el registro: ' + nolei.join(', ') + '.' : '');
    $('#tf').innerHTML = D.fortunas.map(function (f) { return '<tr><td>' + esc(f.n) + '</td><td>' + n(f.total) + '</td><td>' + esc(f.via) + '</td><td>' + (f.pais === 'ES' ? esc(f.municipio) : f.pais ? 'fuera de España' : 'sin registro') + '</td></tr>'; }).join('');
    $('#tfn').textContent = 'Valor de sus participaciones en bolsa el ' + fecha(D.fechas.patrimonios) + ', en millones de euros. La sede es la de la empresa cotizada donde tienen más valor: no indica dónde viven.';
    $('#fbd').textContent = fecha(D.generado);
  }

  /* ================= Portada: series de largo plazo (salen de los paneles de Trabajadores, Presupuestos y Mapa de sedes) ================= */
  function largoPlazo(T, P, S) {
    GOB = P.gobiernos; base();
    var n = function (v, d) { return v == null ? '–' : Number(v).toLocaleString('es-ES', { minimumFractionDigits: d || 0, maximumFractionDigits: d || 0, useGrouping: 'always' }); };
    var ult = function (s) { return s[s.length - 1]; }, col = function (s, k) { return s.map(function (x) { return x[k]; }); };
    var MESES = 'enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre'.split(' ');
    var C = P.cuentas.serie, c = ult(C), D0 = C[0][0], t = ult(P.trimestre.serie), A = T.afiliacion.serie, a = ult(A), E = T.epa.serie, e = ult(E), B = S.asalariadas.filter(function (x) { return x[0] >= D0; }), b = ult(B);
    /* Media de los meses o trimestres publicados de cada año */
    var medias = function (s, ks) {
      var g = {}; s.forEach(function (x) { var y = +x[0].slice(0, 4); if (y >= D0) (g[y] = g[y] || []).push(x); });
      return Object.keys(g).map(function (y) { return [+y].concat(ks.map(function (k) { return g[y].reduce(function (r, x) { return r + x[k]; }, 0) / g[y].length; })); });
    };
    var AM = medias(A, [1, 3]), EM = medias(E, [3]), mes = MESES[+a[0].slice(5) - 1], ya = a[0].slice(0, 4), a1 = A[A.length - 13], tri = function (q) { return q.slice(-1) + '.º trim. ' + q.slice(0, 4); };
    $('#kpis-largo').innerHTML = [
      ['trabajadores', 'Afiliados a la Seguridad Social', n(a[1] / 1e6, 2) + ' M', sg(a[1] - a1[1]) + ' en un año · ' + mes + ' ' + ya],
      ['mapa-sedes', 'Empresas con asalariados', n(b[1] / 1e6, 2) + ' M', '1 de enero de ' + b[0]],
      ['presupuestos', 'Deuda pública', n(t[2], 1) + ' %', 'del PIB · ' + n(t[1]) + ' M€ · ' + tri(t[0])],
      ['presupuestos', c[3] < 0 ? 'Déficit público' : 'Superávit público', n(Math.abs(c[7]), 1) + ' %', 'del PIB · ' + n(Math.abs(c[3])) + ' M€ · ' + c[0]],
      ['presupuestos', 'Intereses de la deuda', n(c[4]) + ' M€', n(c[4] / c[1] * 100, 1) + ' % de los ingresos · ' + c[0]]
    ].map(function (k) { return '<a class="kpi" href="/brujula/' + k[0] + '/"><span>' + esc(k[1]) + '</span><b>' + esc(k[2]) + '</b><small>' + esc(k[3]) + '</small></a>'; }).join('');
    leyendaGob('gob-inicio', D0, +ya, 'también pesan la economía mundial y otras administraciones.');

    var idx = { mode: 'index', intersect: false }, sinX = { grid: { display: false } }, eje = function (txt, d, mas) { return Object.assign({ title: { display: innerWidth > 700, text: txt }, ticks: { callback: function (v) { return n(v, d); } } }, mas || {}); };
    var linea = function (d, color, fondo) { return [{ data: d, borderColor: color, backgroundColor: fondo, fill: true, tension: .2, pointRadius: 1.5, borderWidth: 2 }]; };
    chartG('ic-cot', { type: 'bar', data: { labels: col(AM, 0), datasets: [
      { label: 'Asalariados y resto', data: AM.map(function (x) { return (x[1] - x[2]) / 1e6; }), backgroundColor: COL.ok }, { label: 'Autónomos', data: AM.map(function (x) { return x[2] / 1e6; }), backgroundColor: COL.acc }] },
      options: { interaction: idx, plugins: { legend: leyenda, tooltip: { callbacks: { label: function (i) { return i.dataset.label + ': ' + n(i.parsed.y, 2) + ' millones'; }, afterBody: function (i) { return 'Total: ' + n(AM[i[0].dataIndex][1] / 1e6, 2) + ' millones'; } } } }, scales: { x: Object.assign({ stacked: true }, sinX), y: eje('millones de afiliados', 0, { stacked: true }) } } });
    $('#ic-cotn').textContent = 'Media de cada año' + (mes === 'diciembre' ? '' : '; en ' + ya + ', hasta ' + mes) + '. Fuente: Seguridad Social, afiliados medios.';
    chartG('ic-emp', { type: 'line', data: { labels: col(B, 0), datasets: linea(B.map(function (x) { return x[1] / 1e6; }), COL.blue, 'rgba(96,165,250,.15)') },
      options: { interaction: idx, plugins: { legend: { display: false }, rupt: { anios: [2023], texto: ' ' }, tooltip: { callbacks: { label: function (i) { return n(B[i.dataIndex][1]) + ' empresas'; } } } }, scales: { x: sinX, y: eje('millones de empresas', 2) } } });
    $('#ic-empn').textContent = 'A 1 de enero de cada año. El eje no empieza en cero. La línea discontinua marca un cambio en la definición de empresa activa: el INE avisa de que las cifras posteriores no son comparables con las anteriores. Fuente: INE, Directorio Central de Empresas.';
    chartG('ic-paro', { type: 'line', data: { labels: col(EM, 0), datasets: linea(col(EM, 1), COL.bad, 'rgba(248,113,113,.15)') },
      options: { interaction: idx, plugins: { legend: { display: false }, tooltip: { callbacks: { label: function (i) { return n(i.parsed.y, 1) + ' % de paro'; } } } }, scales: { x: sinX, y: eje('% de la población activa', 0, { min: 0 }) } } });
    $('#ic-paron').textContent = 'Media de los trimestres de cada año' + (e[0].slice(-1) === '4' ? '' : '; en ' + e[0].slice(0, 4) + ', hasta el ' + e[0].slice(-1) + '.º') + '. Último dato: ' + n(e[3], 2) + ' % (' + tri(e[0]) + '). Fuente: INE, Encuesta de Población Activa.';
    chartG('ic-deuda', { data: { labels: col(C, 0), datasets: [
      { type: 'line', label: 'Deuda', data: col(C, 6), borderColor: COL.bad, backgroundColor: COL.bad, tension: .2, pointRadius: 1.5, borderWidth: 2, order: 1 },
      { type: 'bar', label: 'Déficit', data: C.map(function (x) { return -x[7]; }), backgroundColor: C.map(function (x) { return x[7] >= 0 ? COL.ok : '#fb923c'; }), order: 2 }] },
      options: { interaction: idx, plugins: { legend: leyenda, tooltip: { callbacks: { label: function (i) { var x = C[i.dataIndex]; return i.datasetIndex ? (x[7] < 0 ? 'Déficit: ' : 'Superávit: ') + n(Math.abs(x[7]), 1) + ' % del PIB' : 'Deuda: ' + n(x[6], 1) + ' % del PIB'; } } } }, scales: { x: sinX, y: eje('% del PIB', 0) } } });
    $('#ic-deudan').textContent = 'Total de las administraciones públicas a cierre de año, en % del PIB. Las barras verdes, por debajo de cero, son años con superávit. Fuente: Eurostat e IGAE.';
  }

  /* ================= Comparativas: España, la UE y el G7 ================= */
  function comparativas(D) {
    GOB = D.gobiernos; base();
    var n = function (v, d) { return v == null ? '–' : Number(v).toLocaleString('es-ES', { minimumFractionDigits: d || 0, maximumFractionDigits: d || 0, useGrouping: 'always' }).replace('-', '−'); };
    var col = function (s, k) { return s.map(function (x) { return x[k]; }); }, ult = function (s) { return s[s.length - 1]; }, I = {}, G = D.g7, W = {};
    D.indicadores.forEach(function (x) { I[x.id] = x; }); G.indicadores.forEach(function (x) { W[x.id] = x; });
    var MES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'], mes = function (m) { return MES[+m.slice(5) - 1] + ' de ' + m.slice(0, 4); };
    var val = function (x, v, largo) { return v == null ? 'sin dato' : n(v, x.dec) + (x.unidad === '%' ? ' %' : x.unidad === '$' ? ' $' : x.unidad === 'años' ? ' años' : x.unidad === '% del PIB' ? (largo ? ' % del PIB' : ' %') : ''); };
    var idx = { mode: 'index', intersect: false }, sinX = { grid: { display: false } };
    var L = function (label, data, c, w, raya) { return { label: label, data: data, borderColor: c, backgroundColor: c, borderWidth: w || 2, borderDash: raya ? [6, 4] : [], pointRadius: 0, pointHoverRadius: 4, tension: 0, spanGaps: true }; };
    var tono = function (x, d) { d = +d.toFixed(x.dec); return !x.mejor || !d ? 'fl' : d * x.mejor > 0 ? 'up' : 'dn'; };

    var P = D.mensual.paro, F = D.mensual.inflacion, e = ult(D.euros.serie), k = function (id) { return ult(I[id].serie); };
    $('#fecha').textContent = 'Datos anuales: ' + I.pib.anio + ' · Paro: ' + mes(P.mes) + ' · Precios: ' + mes(F.mes);
    kpis([['PIB por habitante', n(k('pib')[1]) + ' de 100', 'la UE es 100, con los precios igualados; ' + I.pib.anio],
          ['En euros', n(e[1]) + ' €', 'por habitante en ' + e[0] + '; UE, ' + n(e[2]) + ' €'],
          ['Tasa de paro', n(P.espana, 1) + ' %', mes(P.mes) + '; UE, ' + n(P.ue, 1) + ' %'],
          ['Inflación', n(F.espana, 1) + ' %', 'en 12 meses, ' + mes(F.mes) + '; UE, ' + n(F.ue, 1) + ' %'],
          ['Deuda pública', n(k('deuda')[1], 1) + ' %', 'del PIB en ' + I.deuda.anio + '; UE, ' + n(k('deuda')[2], 1) + ' %']]);

    /* Resumen */
    $('#res').innerHTML = D.indicadores.map(function (x) {
      var u = ult(x.serie), d = u[1] - u[2], a = x.antes;
      return '<tr><td style="white-space:normal;min-width:150px"><a href="#ranking" data-i="' + x.id + '">' + esc(x.nombre) + '</a> <small style="color:var(--mut)">' + esc(x.unidad) + ', ' + x.anio + '</small></td><td style="color:var(--acc)">' + n(u[1], x.dec) + '</td><td>' + n(u[2], x.dec) + '</td><td class="' + tono(x, d) + '">' + (+d.toFixed(x.dec) > 0 ? '+' : '') + n(d, x.dec) +
        '</td><td>' + x.puesto + '.º</td><td>' + (a ? n(a[1], x.dec) : '–') + '</td><td>' + (a ? n(a[2], x.dec) : '–') + '</td><td>' + (a ? a[3] + '.º' : '–') + '</td></tr>';
    }).join('');
    $('#resn').textContent = 'Puesto entre los 27, de la cifra más alta a la más baja: ser el 1.º en paro significa tener la tasa más alta. En verde, España está mejor que la media de la UE; en rojo, peor; en gris, igual o depende de cómo se mire. Las columnas de «hace 10 años» comparan con el mismo dato una década antes.';

    /* Ranking y evolución del indicador elegido */
    var sel = $('#ind');
    sel.innerHTML = D.indicadores.map(function (x) { return '<option value="' + x.id + '">' + esc(x.nombre) + '</option>'; }).join('');
    function pinta() {
      var x = I[sel.value], u = ult(x.serie), R = x.ranking.map(function (r) { return [r[0], r[1], 0]; }).concat([['Unión Europea', u[2], 1]]).sort(function (a, b) { return b[1] - a[1] || a[2] - b[2]; });
      var eje = { ticks: { callback: function (v) { return n(v) + (x.unidad === '%' || x.unidad === '% del PIB' ? ' %' : ''); } } };
      if (x.id === 'vida') eje.min = 70;
      chart('rank', { type: 'bar', data: { labels: col(R, 0), datasets: [{ data: col(R, 1), backgroundColor: R.map(function (r) { return r[0] === 'España' ? COL.acc : r[2] ? '#e2e8f0' : 'rgba(96,165,250,.55)'; }) }] },
        options: { indexAxis: 'y', plugins: { legend: { display: false }, tooltip: { callbacks: { label: function (t) { return val(x, t.parsed.x, 1) + (x.unidad === 'UE = 100' ? ' (UE = 100)' : ''); } } } }, scales: { x: eje, y: { grid: { display: false }, ticks: { autoSkip: false, font: { size: 11 }, color: function (t) { return R[t.index] && R[t.index][0] === 'España' ? COL.acc : COL.mut; } } } } } });
      $('#ranka').textContent = '(' + x.anio + ')';
      var empate = x.ranking.filter(function (r) { return r[1] === u[1]; }).length > 1;
      $('#rankn').textContent = x.que + ' España ocupa el puesto ' + x.puesto + ' de 27, de más a menos' + (empate ? ', empatada con otro país' : '') + '.' + (x.id === 'vida' ? ' El eje empieza en 70 años.' : '');
      var y = Object.assign({}, eje); delete y.min;
      chart('evo', { type: 'line', plugins: [rupt], data: { labels: col(x.serie, 0), datasets: [L('España', col(x.serie, 1), COL.acc, 2.5), L('Unión Europea', col(x.serie, 2), '#e2e8f0', 2, 1)] },
        options: { interaction: idx, plugins: { legend: leyenda, rupt: { anios: x.rupturas, texto: ' ' }, tooltip: { callbacks: { label: function (t) { return t.dataset.label + ': ' + val(x, t.parsed.y, 1); } } } }, scales: { x: sinX, y: y } } });
      $('#evoa').textContent = x.nombre;
      $('#evon').innerHTML = 'El eje vertical no siempre empieza en cero.' + (x.rupturas.length ? ' Las líneas verticales marcan un cambio en la forma de medirlo en España: las cifras de antes y de después no son del todo comparables.' : '') + (x.serie.some(function (r) { return r[2] == null; }) ? ' Los primeros años no tienen media europea.' : '') + ' Fuente: <a href="https://ec.europa.eu/eurostat/databrowser/view/' + x.tabla + '/default/table?lang=en">Eurostat, ' + x.tabla + '</a>.';
    }
    sel.onchange = pinta; pinta();
    $('#res').addEventListener('click', function (ev) { var a = ev.target.closest('a[data-i]'); if (a) { sel.value = a.getAttribute('data-i'); pinta(); } });

    /* Convergencia */
    var C = D.convergencia, c = C.serie, CC = [COL.acc, '#60a5fa', '#a78bfa', '#34d399', '#f472b6', '#fb923c'], mx = c.slice().sort(function (a, b) { return b[1] - a[1]; })[0], uc = ult(c);
    chartG('conv', { type: 'line', data: { labels: col(c, 0), datasets: C.campos.slice(1).map(function (p, i) { return L(p, col(c, i + 1), CC[i], i ? 1.6 : 3); }) },
      options: { interaction: idx, plugins: { legend: leyenda, tooltip: { callbacks: { label: function (t) { return t.dataset.label + ': ' + n(t.parsed.y, 0); } } } }, scales: { x: sinX, y: { title: { display: true, text: 'UE = 100' } } } } });
    leyendaGob('gob-conv', c[0][0], uc[0], 'también influyen la economía mundial, la población y lo que hagan los demás países.');
    $('#convn').textContent = 'PIB por habitante con los precios igualados entre países; 100 es la media de los 27 países actuales. España alcanzó su máximo en ' + mx[0] + ' (' + n(mx[1]) + ') y en ' + uc[0] + ' está en ' + n(uc[1]) + '. Italia ha pasado de ' + n(c[0][4]) + ' a ' + n(uc[4]) + ' y Polonia, de ' + n(c[0][6]) + ' a ' + n(uc[6]) + ' desde ' + c[0][0] + '. El eje no empieza en cero.';

    /* G7 */
    var per = function (p) { return p.length > 4 ? MES[+p.slice(5) - 1].slice(0, 3) + ' ' + p.slice(0, 4) : p; };
    $('#g7h').innerHTML = '<th>País</th>' + G.indicadores.map(function (x) { return '<th style="white-space:normal;min-width:92px">' + esc(x.nombre) + ' <small>' + esc(x.unidad) + ', ' + per(x.periodo) + '</small></th>'; }).join('');
    var fila = function (nom, f, est) { return '<tr' + (est ? ' style="' + est + '"' : '') + '><td>' + nom + '</td>' + G.indicadores.map(function (x) { return '<td>' + n(f(x), x.dec) + '</td>'; }).join('') + '</tr>'; };
    $('#g7').innerHTML = G.paises.map(function (p) { return fila(p, function (x) { return x.datos[p]; }, p === 'España' ? 'color:var(--acc)' : ''); }).join('') + fila('Media de la UE', function (x) { return x.ue; }, 'color:var(--mut)') + fila('Media del G7', function (x) { return x.g7; }, 'color:var(--mut)');
    $('#g7n').textContent = 'España no es miembro del G7: se incluye para comparar. Los importes son dólares que descuentan la diferencia de precios entre países, así que no coinciden con el cambio a euros: los del PIB, a precios de 2021, y los salarios, a precios de ' + G.base_salario + '. El guion indica que la fuente no publica esa media. El FMI puede revisar los últimos datos de deuda, déficit e inflación.';
    var SG = { pib: W.pib, salario: W.salario, deuda: W.deuda }, CG = [COL.acc, '#60a5fa', '#f87171', '#e2e8f0', '#a78bfa', '#34d399', '#f472b6', '#fb923c'];
    var TX = { pib: 'PIB por habitante, descontadas la inflación y la diferencia de precios entre países (dólares de 2021). Fuente: Banco Mundial.', salario: 'Salario bruto medio equivalente a jornada completa, descontadas la inflación y la diferencia de precios (dólares de ' + G.base_salario + '). Fuente: OCDE.', deuda: 'Deuda bruta de todas las administraciones, en % del PIB. Fuente: FMI.' };
    tabs('g7m', [['pib', 'PIB por habitante'], ['salario', 'Salario medio'], ['deuda', 'Deuda pública']], function (m) {
      var x = SG[m], Z = G.series[m], a = Z[0], z = ult(Z);
      chart('g7c', { type: 'line', data: { labels: col(Z, 0), datasets: G.paises.map(function (p, i) { return L(p, col(Z, i + 1), CG[i], i ? 1.6 : 3); }) },
        options: { interaction: idx, plugins: { legend: leyenda, tooltip: { itemSort: function (p, q) { return q.parsed.y - p.parsed.y; }, callbacks: { label: function (t) { return t.dataset.label + ': ' + val(x, t.parsed.y); } } } }, scales: { x: sinX, y: { min: 0, ticks: { callback: function (v) { return n(v) + (m === 'deuda' ? ' %' : ' $'); } } } } } });
      $('#g7cn').textContent = TX[m] + ' En España ha pasado de ' + val(x, a[1]) + ' en ' + a[0] + ' a ' + val(x, z[1]) + ' en ' + z[0] + (m === 'deuda' ? '.' : ': un ' + n(Math.abs(z[1] / a[1] - 1) * 100) + ' % ' + (z[1] >= a[1] ? 'más' : 'menos') + '.');
    });
    $('#fbd').textContent = fecha(D.generado);
  }

  var page = document.body.getAttribute('data-page');
  var err = function (e) { var m = $('#err'); m.hidden = false; m.textContent = 'No se pudieron cargar los datos: ' + e.message; };
  if (page === 'funcionarios') get('/brujula/data/funcionarios.json').then(funcionarios).catch(err);
  if (page === 'trabajadores') Promise.all([get('/brujula/data/trabajadores.json'), document.fonts ? document.fonts.load('11px Inter').catch(function () {}) : null]).then(function (r) { trabajadores(r[0]); })  // con la fuente cargada, Chart.js no corta las etiquetas
   .catch(err);
  if (page === 'inmigracion') Promise.all([get('/brujula/data/inmigracion.json'), get('/brujula/data/maquetas/espana.geojson'), document.fonts ? document.fonts.load('11px Inter').catch(function () {}) : null]).then(function (r) { inmigracion(r[0], r[1]); }).catch(err);
  if (page === 'vivienda') Promise.all([get('/brujula/data/vivienda.json'), get('/brujula/data/maquetas/espana.geojson'), document.fonts ? document.fonts.load('11px Inter').catch(function () {}) : null]).then(function (r) { vivienda(r[0], r[1]); }).catch(err);
  if (page === 'energia') Promise.all([get('/brujula/data/energia.json'), document.fonts ? document.fonts.load('11px Inter').catch(function () {}) : null]).then(function (r) { energia(r[0]); }).catch(err);
  if (page === 'economia-sumergida') Promise.all([get('/brujula/data/economia-sumergida.json'), get('/brujula/data/maquetas/espana.geojson'), document.fonts ? document.fonts.load('11px Inter').catch(function () {}) : null]).then(function (r) { sumergida(r[0], r[1]); }).catch(err);
  if (page === 'pensiones') Promise.all([get('/brujula/data/pensiones.json'), get('/brujula/data/maquetas/espana.geojson'), document.fonts ? document.fonts.load('11px Inter').catch(function () {}) : null]).then(function (r) { pensiones(r[0], r[1]); }).catch(err);
  if (page === 'presupuestos') Promise.all([get('/brujula/data/presupuestos.json'), document.fonts ? document.fonts.load('11px Inter').catch(function () {}) : null]).then(function (r) { presupuestos(r[0]); }).catch(err);
  if (page === 'ayudas') Promise.all([get('/brujula/data/ayudas.json'), document.fonts ? document.fonts.load('11px Inter').catch(function () {}) : null]).then(function (r) { ayudas(r[0]); }).catch(err);
  if (page === 'sindicatos') Promise.all([get('/brujula/data/sindicatos.json'), document.fonts ? document.fonts.load('11px Inter').catch(function () {}) : null]).then(function (r) { sindicatos(r[0]); }).catch(err);
  if (page === 'educacion') Promise.all([get('/brujula/data/educacion.json'), document.fonts ? document.fonts.load('11px Inter').catch(function () {}) : null]).then(function (r) { educacion(r[0]); }).catch(err);
  if (page === 'territorios') Promise.all([get('/brujula/data/territorios.json'), get('/brujula/data/maquetas/espana.geojson'), document.fonts ? document.fonts.load('11px Inter').catch(function () {}) : null]).then(function (r) { territorios(r[0], r[1]); }).catch(err);
  if (page === 'mapa-sedes') Promise.all([get('/brujula/data/sedes.json'), get('/brujula/data/maquetas/espana.geojson'), document.fonts ? document.fonts.load('11px Inter').catch(function () {}) : null]).then(function (r) { sedes(r[0], r[1]); }).catch(err);
  if (page === 'panel') Promise.all([get('/brujula/data/trabajadores.json'), get('/brujula/data/presupuestos.json'), get('/brujula/data/sedes.json'), document.fonts ? document.fonts.load('11px Inter').catch(function () {}) : null]).then(function (r) { largoPlazo(r[0], r[1], r[2]); }).catch(err);
  if (page === 'comparativas') Promise.all([get('/brujula/data/comparativas.json'), document.fonts ? document.fonts.load('11px Inter').catch(function () {}) : null]).then(function (r) { comparativas(r[0]); }).catch(err);
  if (page === 'smi') get('/brujula/data/salarios.json').then(salarios).catch(err);
})();
