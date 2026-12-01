/* Brújula: maquetas de paneles futuros. Datos de MUESTRA (/brujula/data/maquetas/*.json). */
(function () {
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var NF = {};
  function n(v, d) {
    if (v === null || v === undefined || isNaN(v)) return '–';
    d = d === undefined ? 0 : d;
    NF[d] = NF[d] || new Intl.NumberFormat('es-ES', { minimumFractionDigits: d, maximumFractionDigits: d });
    return NF[d].format(v);
  }
  function sg(v, d) { return (v > 0 ? '+' : '') + n(v, d); }
  function cls(v) { return v > 0 ? 'up' : v < 0 ? 'dn' : 'fl'; }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function get(u) { return fetch(u).then(function (r) { if (!r.ok) throw new Error(u + ' ' + r.status); return r.json(); }); }
  var COL = { acc: '#f5b942', blue: '#60a5fa', ok: '#34d399', bad: '#f87171', mut: '#8e9ab3', line: '#1c2740', violet: '#a78bfa', cyan: '#22d3ee', orange: '#fb923c' };
  var PAL = ['#f5b942', '#60a5fa', '#34d399', '#f87171', '#a78bfa', '#fb923c', '#22d3ee', '#f472b6', '#a3e635', '#94a3b8'];
  var charts = {};

  function chartBase() {
    Chart.defaults.color = COL.mut; Chart.defaults.font.family = 'Inter, system-ui, sans-serif'; Chart.defaults.borderColor = COL.line;
  }
  function chart(id, cfg) {
    if (!$('#' + id)) return null;  // el panel puede no tener ese gráfico
    if (charts[id]) charts[id].destroy();
    cfg.options = Object.assign({ maintainAspectRatio: false }, cfg.options || {});
    charts[id] = new Chart($('#' + id), cfg);
    return charts[id];
  }
  function kpis(list) {
    $('#kpis').innerHTML = list.map(function (k) { return '<div class="kpi"><span>' + esc(k.etiqueta) + '</span><b>' + esc(k.valor) + '</b><small>' + esc(k.nota || '') + '</small></div>'; }).join('');
  }
  function tabs(id, labels, onSel, first) {
    var t = $('#' + id); t.innerHTML = '';
    labels.forEach(function (l, i) {
      var b = document.createElement('button'); b.type = 'button'; b.textContent = l[1]; b.setAttribute('aria-pressed', i === (first || 0) ? 'true' : 'false');
      b.onclick = function () { t.querySelectorAll('button').forEach(function (x) { x.setAttribute('aria-pressed', 'false'); }); b.setAttribute('aria-pressed', 'true'); onSel(l[0]); };
      t.appendChild(b);
    });
    onSel(labels[first || 0][0]);
  }
  function lerp(a, b, t) { return Math.round(a + (b - a) * t); }
  function hex(c) { return [parseInt(c.slice(1, 3), 16), parseInt(c.slice(3, 5), 16), parseInt(c.slice(5, 7), 16)]; }
  function mezcla(c1, c2, t) { var a = hex(c1), b = hex(c2); t = Math.max(0, Math.min(1, t)); return 'rgb(' + lerp(a[0], b[0], t) + ',' + lerp(a[1], b[1], t) + ',' + lerp(a[2], b[2], t) + ')'; }

  /* ================= Gobiernos: bandas de color por partido en los gráficos anuales ================= */
  var GOB = [];
  function gobEn(a) { var t = a + .5; for (var i = 0; i < GOB.length; i++) if (t >= GOB[i].desde && t < GOB[i].hasta) return GOB[i]; return null; }
  function gobTxt(a) { var g = gobEn(a); return g ? g.partido + ' · ' + g.presidente.split(' ').slice(-1)[0] : '–'; }
  var bandas = { id: 'bandas', beforeDatasetsDraw: function (ch) {
    var o = ch.options.plugins && ch.options.plugins.bandas; if (!o || !o.on) return;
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
  /* Como chart(), pero con bandas de gobierno y el gobierno en el tooltip */
  function chartG(id, cfg) {
    cfg.plugins = (cfg.plugins || []).concat([bandas]);
    cfg.options = cfg.options || {};
    var pl = Object.assign({}, cfg.options.plugins), tt = Object.assign({}, pl.tooltip);
    tt.callbacks = Object.assign({ footer: function (it) { return it.length ? 'Gobierno: ' + gobTxt(parseInt(it[0].label, 10)) : ''; } }, tt.callbacks);
    pl.bandas = { on: true }; pl.tooltip = tt; cfg.options.plugins = pl;
    return chart(id, cfg);
  }
  function leyendaGob(id, desde) {
    var el = $('#' + id); if (!el) return;
    el.innerHTML = GOB.filter(function (g) { return g.hasta > desde + .5; }).map(function (g) {
      var f = function (v) { return v >= 2100 ? 'hoy' : Math.floor(v); };
      return '<span class="chip"><i style="background:' + g.color + '"></i>' + esc(g.partido) + ' · ' + esc(g.presidente) + ' (' + Math.floor(Math.max(g.desde, desde)) + '–' + f(g.hasta) + ')</span>';
    }).join('') + '<span class="chipn">El color indica el partido del presidente del Gobierno a mitad de año. No implica que el resultado dependa de quién gobernaba.</span>';
  }
  function fila(vals) { return '<tr>' + vals.map(function (v, i) { return '<td' + (i === 1 && typeof v === 'string' && v.indexOf('<') === -1 ? '' : '') + '>' + v + '</td>'; }).join('') + '</tr>'; }
  function gobPill(a) { var g = gobEn(a); return g ? '<span class="pill" style="color:' + g.color + ';border-color:' + g.color + '">' + esc(gobTxt(a)) + '</span>' : '–'; }

  function pensionesExtra(p) {
    var c = p.cotizantes;
    chartG('cotiz', { type: 'line', data: { labels: c.map(function (x) { return x.anio; }), datasets: [
      { label: 'Cotizantes (millones)', data: c.map(function (x) { return x.total; }), borderColor: COL.ok, backgroundColor: COL.ok, tension: .25, pointRadius: 1.5, yAxisID: 'y' },
      { label: 'Pensiones en vigor (millones)', data: c.map(function (x) { return x.pensiones; }), borderColor: COL.acc, backgroundColor: COL.acc, tension: .25, pointRadius: 1.5, yAxisID: 'y' },
      { label: 'Cotizantes por pensionista', data: c.map(function (x) { return x.ratio; }), borderColor: COL.blue, backgroundColor: COL.blue, borderDash: [5, 4], tension: .25, pointRadius: 0, yAxisID: 'y1' }] },
      options: { interaction: { mode: 'index', intersect: false }, scales: { y: { position: 'left', title: { display: true, text: 'millones' } }, y1: { position: 'right', grid: { drawOnChartArea: false }, min: 1.5, max: 3, title: { display: true, text: 'por pensionista' } } } } });
    leyendaGob('gob-cotiz', 2004);
    var P = p.piramide, GR = P.grupos.slice().reverse();
    tabs('piratabs', P.anios.map(function (a, i) { return [i, String(a.anio)]; }), function (i) {
      var a = P.anios[i];
      chart('pira', { type: 'bar', data: { labels: GR, datasets: [
        { label: 'Hombres', data: a.hombres.slice().reverse().map(function (v) { return -v; }), backgroundColor: COL.blue },
        { label: 'Mujeres', data: a.mujeres.slice().reverse(), backgroundColor: COL.acc }] },
        options: { indexAxis: 'y', categoryPercentage: 1, barPercentage: .95, scales: { x: { stacked: true, ticks: { callback: function (v) { return n(Math.abs(v)); } }, title: { display: true, text: 'miles de personas' } }, y: { stacked: true } },
          plugins: { tooltip: { callbacks: { label: function (ctx) { return ctx.dataset.label + ': ' + n(Math.abs(ctx.parsed.x)) + ' mil'; } } } } } });
      $('#pirakpi').innerHTML = '<span class="chip"><b>' + n(a.poblacion_miles / 1000, 1) + ' M</b> habitantes</span><span class="chip"><b>' + n(a.pct_65, 1) + ' %</b> tiene 65 años o más</span><span class="chip"><b>' + n(a.ratio_dependencia, 1) + ' %</b> ratio de dependencia (65+ / 16-64)</span>';
    });
    chart('dep', { type: 'line', data: { labels: p.dependencia.map(function (x) { return x.anio; }), datasets: [{ label: 'Ratio de dependencia (%)', data: p.dependencia.map(function (x) { return x.ratio; }), borderColor: COL.bad, backgroundColor: 'rgba(248,113,113,.15)', fill: true, tension: .3, pointRadius: 2 }] }, options: { plugins: { legend: { display: false } } } });
  }

  function sindicatosExtra(s) {
    var S = s.subvenciones, K = ['CCOO', 'UGT', 'USO', 'Otros'];
    chartG('subv', { type: 'bar', data: { labels: S.map(function (x) { return x.anio; }), datasets: K.map(function (k, i) { return { label: k, data: S.map(function (x) { return x[k]; }), backgroundColor: PAL[i] }; }) },
      options: { scales: { x: { stacked: true }, y: { stacked: true, title: { display: true, text: 'M€' } } }, interaction: { mode: 'index', intersect: false }, plugins: { legend: { position: 'bottom', labels: { boxWidth: 10 } } } } });
    var H = s.huelgas;
    chartG('huelgas', { data: { labels: H.map(function (x) { return x.anio; }), datasets: [
      { type: 'bar', label: 'Huelgas (nº)', data: H.map(function (x) { return x.n_huelgas; }), backgroundColor: 'rgba(251,146,60,.7)', yAxisID: 'y' },
      { type: 'line', label: 'Jornadas perdidas (miles)', data: H.map(function (x) { return x.jornadas_perdidas_miles; }), borderColor: COL.bad, backgroundColor: COL.bad, tension: .25, pointRadius: 2, yAxisID: 'y1' }] },
      options: { interaction: { mode: 'index', intersect: false }, scales: { y: { position: 'left', title: { display: true, text: 'huelgas' } }, y1: { position: 'right', grid: { drawOnChartArea: false }, title: { display: true, text: 'jornadas (miles)' } } }, plugins: { legend: { position: 'bottom', labels: { boxWidth: 10 } } } } });
    chartG('afil', { type: 'line', data: { labels: s.afiliacion.map(function (x) { return x.anio; }), datasets: [
      { label: 'CCOO (miles)', data: s.afiliacion.map(function (x) { return x.ccoo; }), borderColor: COL.bad, backgroundColor: COL.bad, tension: .25, pointRadius: 1.5 },
      { label: 'UGT (miles)', data: s.afiliacion.map(function (x) { return x.ugt; }), borderColor: COL.blue, backgroundColor: COL.blue, tension: .25, pointRadius: 1.5 }] }, options: { interaction: { mode: 'index', intersect: false } } });
    ['gob-subv', 'gob-huelgas', 'gob-afil'].forEach(function (id) { leyendaGob(id, 2004); });
    $('#tby').innerHTML = S.slice().reverse().map(function (x, i) {
      var h = H[H.length - 1 - i];
      return fila([x.anio, gobPill(x.anio), n(x.total, 1), n(h.n_huelgas), n(h.participantes_miles), n(h.jornadas_perdidas_miles), h.general ? '<span class="pill warn">Huelga general</span>' : '']);
    }).join('');
  }

  function ayudasExtra(a) {
    var E_ = a.evolucion, tot = E_.anios.map(function (_, i) { return E_.series.reduce(function (s, x) { return s + x.valores[i]; }, 0); });
    chartG('evol', { type: 'bar', data: { labels: E_.anios, datasets: E_.series.map(function (s, i) { return { label: s.destinatario, data: s.valores, backgroundColor: PAL[i % PAL.length] }; }) },
      options: { scales: { x: { stacked: true }, y: { stacked: true, title: { display: true, text: 'M€ concedidos' } } }, interaction: { mode: 'index', intersect: false }, plugins: { legend: { position: 'bottom', labels: { boxWidth: 10 } } } } });
    leyendaGob('gob-evol', 2012);
    $('#tby').innerHTML = E_.anios.map(function (y, i) { return [y, tot[i], i ? (tot[i] / tot[i - 1] - 1) * 100 : null]; }).reverse().map(function (r) {
      return fila([r[0], gobPill(r[0]), n(r[1]), r[2] === null ? '–' : '<span class="' + cls(r[2]) + '">' + sg(r[2], 1) + ' %</span>']);
    }).join('');
  }

  function presupuestosExtra(p) {
    var D = p.deuda, S = D.serie, F = D.flujo;
    chartG('deuda', { data: { labels: S.map(function (x) { return x.anio; }), datasets: [
      { type: 'line', label: 'Deuda pública (% del PIB)', data: S.map(function (x) { return x.deuda_pib; }), borderColor: COL.bad, backgroundColor: COL.bad, tension: .25, pointRadius: 1.5, yAxisID: 'y', order: 1 },
      { type: 'bar', label: 'Déficit (% del PIB; negativo = superávit)', data: S.map(function (x) { return -x.deficit_pib; }), backgroundColor: S.map(function (x) { return x.deficit_pib >= 0 ? 'rgba(52,211,153,.75)' : 'rgba(251,146,60,.7)'; }), yAxisID: 'y1', order: 2 }] },
      options: { interaction: { mode: 'index', intersect: false }, scales: { y: { position: 'left', min: 20, max: 130, title: { display: true, text: 'deuda, % del PIB' } }, y1: { position: 'right', min: -4, max: 14, grid: { drawOnChartArea: false }, title: { display: true, text: 'déficit, % del PIB' } } }, plugins: { legend: { position: 'bottom', labels: { boxWidth: 10 } } } } });
    chartG('interes', { data: { labels: S.map(function (x) { return x.anio; }), datasets: [
      { type: 'bar', label: 'Intereses (mil M€)', data: S.map(function (x) { return x.intereses_meur / 1000; }), backgroundColor: 'rgba(248,113,113,.6)', yAxisID: 'y' },
      { type: 'line', label: '% de los ingresos públicos', data: S.map(function (x) { return x.intereses_pct_ingresos; }), borderColor: COL.acc, backgroundColor: COL.acc, tension: .25, pointRadius: 1.5, yAxisID: 'y1' }] },
      options: { interaction: { mode: 'index', intersect: false }, scales: { y: { position: 'left', title: { display: true, text: 'mil M€' } }, y1: { position: 'right', grid: { drawOnChartArea: false }, title: { display: true, text: '% de los ingresos' } } }, plugins: { legend: { position: 'bottom', labels: { boxWidth: 10 } } } } });
    chartG('aumento', { type: 'bar', data: { labels: D.aumento.map(function (x) { return x.anio; }), datasets: [
      { label: 'Déficit primario (antes de intereses)', data: D.aumento.map(function (x) { return x.primario; }), backgroundColor: COL.blue },
      { label: 'Intereses de la deuda', data: D.aumento.map(function (x) { return x.intereses; }), backgroundColor: COL.bad }] },
      options: { interaction: { mode: 'index', intersect: false }, scales: { x: { stacked: true }, y: { stacked: true, title: { display: true, text: 'mil M€ (por encima de 0: se crea deuda; por debajo: se reduce)' } } }, plugins: { legend: { position: 'bottom', labels: { boxWidth: 10 } } } } });
    ['gob-deuda', 'gob-interes', 'gob-aumento'].forEach(function (id) { leyendaGob(id, 2004); });
    chart('flujo', { type: 'bar', data: { labels: ['Cómo se financia', 'En qué se gasta'], datasets: F.financiacion.map(function (x, i) { return { label: x.concepto, data: [x.pct, null], backgroundColor: [COL.ok, COL.bad][i] }; })
      .concat(F.gasto.map(function (x, i) { return { label: x.politica, data: [null, x.pct], backgroundColor: PAL[i % PAL.length] }; })) },
      options: { indexAxis: 'y', scales: { x: { stacked: true, max: 100, ticks: { callback: function (v) { return v + ' %'; } } }, y: { stacked: true } }, plugins: { legend: { position: 'bottom', labels: { boxWidth: 10, font: { size: 10 } } }, tooltip: { callbacks: { label: function (c) { return c.dataset.label + ': ' + n(c.parsed.x, 1) + ' %'; } } } } } });
    var deudaNueva = F.financiacion[1].pct, interes = F.gasto.filter(function (x) { return x.politica.indexOf('Intereses') === 0; })[0].pct;
    $('#frase').innerHTML = 'De cada 100 € que gastan las administraciones en ' + F.anio + ', <b>' + n(deudaNueva, 1) + ' €</b> se financian con deuda nueva y <b>' + n(interes, 1) + ' €</b> se van en pagar los intereses de la deuda anterior.';
    chart('admin', { type: 'bar', data: { labels: D.por_administracion.map(function (x) { return x.admin; }), datasets: [{ label: '% del PIB', data: D.por_administracion.map(function (x) { return x.pct_pib; }), backgroundColor: COL.acc }] }, options: { indexAxis: 'y', plugins: { legend: { display: false } } } });
    chart('tenedores', { type: 'doughnut', data: { labels: D.tenedores.map(function (x) { return x.tenedor; }), datasets: [{ data: D.tenedores.map(function (x) { return x.pct; }), backgroundColor: PAL, borderColor: '#0d1322' }] }, options: { plugins: { legend: { position: 'bottom', labels: { boxWidth: 10, font: { size: 10 } } } } } });
    chart('uso', { type: 'bar', data: { labels: D.uso_gasto.map(function (x) { return x.uso; }), datasets: [{ label: '% del gasto', data: D.uso_gasto.map(function (x) { return x.pct; }), backgroundColor: [COL.blue, COL.ok, COL.acc, COL.bad, COL.mut] }] }, options: { indexAxis: 'y', plugins: { legend: { display: false } } } });
  }

  function pensionesFinan(p) {
    var f = p.financiacion;
    chartG('finan', { data: { labels: f.anios, datasets: [
      { type: 'bar', label: 'Cotizaciones sociales (mil M€)', data: f.cotizaciones, backgroundColor: COL.ok, stack: 'a', yAxisID: 'y' },
      { type: 'bar', label: 'Transferencias del Estado (mil M€)', data: f.transferencias, backgroundColor: COL.bad, stack: 'a', yAxisID: 'y' },
      { type: 'line', label: 'Fondo de reserva (mil M€)', data: f.fondo_reserva, borderColor: COL.acc, backgroundColor: COL.acc, tension: .25, pointRadius: 2, yAxisID: 'y1' }] },
      options: { interaction: { mode: 'index', intersect: false }, scales: { x: { stacked: true }, y: { stacked: true, position: 'left', title: { display: true, text: 'mil M€' } }, y1: { position: 'right', grid: { drawOnChartArea: false }, title: { display: true, text: 'Fondo de reserva (mil M€)' } } }, plugins: { legend: { position: 'bottom', labels: { boxWidth: 10 } } } } });
    leyendaGob('gob-finan', 2012);
  }

  function inicioLargo(m) {
    GOB = m.gobiernos; chartBase();
    var I = m.inicio;
    chartG('ic-cot', { type: 'bar', data: { labels: I.anios, datasets: [
      { label: 'Asalariados y resto (millones)', data: I.asalariados, backgroundColor: COL.ok },
      { label: 'Autónomos (millones)', data: I.autonomos, backgroundColor: COL.acc }] },
      options: { scales: { x: { stacked: true }, y: { stacked: true, title: { display: true, text: 'millones de cotizantes' } } }, interaction: { mode: 'index', intersect: false }, plugins: { legend: { position: 'bottom', labels: { boxWidth: 10 } } } } });
    chartG('ic-emp', { type: 'line', data: { labels: I.anios, datasets: [{ label: 'Empresas con asalariados (millones)', data: I.empresas, borderColor: COL.blue, backgroundColor: 'rgba(96,165,250,.15)', fill: true, tension: .25, pointRadius: 1.5 }] },
      options: { interaction: { mode: 'index', intersect: false }, plugins: { legend: { display: false } }, scales: { y: { title: { display: true, text: 'millones de empresas' } } } } });
    chartG('ic-paro', { type: 'line', data: { labels: I.anios, datasets: [{ label: 'Tasa de paro EPA (%)', data: I.paro, borderColor: COL.bad, backgroundColor: 'rgba(248,113,113,.15)', fill: true, tension: .25, pointRadius: 1.5 }] },
      options: { interaction: { mode: 'index', intersect: false }, plugins: { legend: { display: false } }, scales: { y: { title: { display: true, text: '% de la población activa' } } } } });
    leyendaGob('gob-inicio', 2004);
    $('#kpis-muestra').innerHTML = I.kpis.map(function (k) { return '<div class="kpi"><span>' + esc(k.etiqueta) + '</span><b>' + esc(k.valor) + '</b><small>' + esc(k.nota) + '</small></div>'; }).join('');
    chartG('ic-deuda', { data: { labels: I.anios, datasets: [
      { type: 'line', label: 'Deuda pública (% del PIB)', data: I.deuda_pib, borderColor: COL.bad, backgroundColor: COL.bad, tension: .25, pointRadius: 1.5, yAxisID: 'y', order: 1 },
      { type: 'bar', label: 'Déficit (% del PIB; negativo = superávit)', data: I.deficit_pib.map(function (v) { return -v; }), backgroundColor: I.deficit_pib.map(function (v) { return v >= 0 ? 'rgba(52,211,153,.75)' : 'rgba(251,146,60,.7)'; }), yAxisID: 'y1', order: 2 }] },
      options: { interaction: { mode: 'index', intersect: false }, scales: { y: { position: 'left', min: 20, max: 130, title: { display: true, text: 'deuda, % del PIB' } }, y1: { position: 'right', min: -4, max: 14, grid: { drawOnChartArea: false }, title: { display: true, text: 'déficit, % del PIB' } } }, plugins: { legend: { position: 'bottom', labels: { boxWidth: 10 } } } } });
  }

  /* ================= Pensiones ================= */
  function pensiones(m) {
    GOB = m.gobiernos; var p = m.pensiones; kpis(p.kpis); chartBase(); pensionesExtra(p); pensionesFinan(p);
    chart('gasto', { data: { labels: p.evolucion.map(function (x) { return x.anio; }), datasets: [
      { type: 'bar', label: 'Gasto (M€)', data: p.evolucion.map(function (x) { return x.gasto_meur; }), backgroundColor: 'rgba(245,185,66,.55)', yAxisID: 'y' },
      { type: 'line', label: '% del PIB', data: p.evolucion.map(function (x) { return x.pct_pib; }), borderColor: COL.blue, backgroundColor: COL.blue, yAxisID: 'y1', tension: .25, pointRadius: 2 }] },
      options: { interaction: { mode: 'index', intersect: false }, scales: { y: { position: 'left' }, y1: { position: 'right', grid: { drawOnChartArea: false }, ticks: { callback: function (v) { return v + ' %'; } } } } } });
    chart('tipo', { type: 'doughnut', data: { labels: p.por_tipo.map(function (x) { return x.tipo; }), datasets: [{ data: p.por_tipo.map(function (x) { return x.n; }), backgroundColor: PAL, borderColor: '#0d1322' }] },
      options: { plugins: { legend: { position: 'right', labels: { boxWidth: 12 } } } } });
    var cc = p.por_ccaa.slice().sort(function (a, b) { return b.pension_media - a.pension_media; });
    chart('ccaa', { type: 'bar', data: { labels: cc.map(function (x) { return x.ccaa; }), datasets: [{ label: '€/mes', data: cc.map(function (x) { return x.pension_media; }), backgroundColor: COL.acc }] }, options: { indexAxis: 'y', plugins: { legend: { display: false } } } });
    chart('reval', { type: 'bar', data: { labels: p.revalorizacion.map(function (x) { return x.anio; }), datasets: [{ label: 'Revalorización (%)', data: p.revalorizacion.map(function (x) { return x.pct; }), backgroundColor: COL.ok }] }, options: { plugins: { legend: { display: false } } } });
    chart('proy', { type: 'line', data: { labels: p.proyeccion.map(function (x) { return x.anio; }), datasets: [{ label: 'Gasto en pensiones (% PIB)', data: p.proyeccion.map(function (x) { return x.pct_pib; }), borderColor: COL.bad, backgroundColor: 'rgba(248,113,113,.15)', fill: true, tension: .3, pointRadius: 2 }] }, options: { plugins: { legend: { display: false } } } });
  }

  /* ================= Sindicatos ================= */
  function sindicatos(m) {
    GOB = m.gobiernos; var s = m.sindicatos; kpis(s.kpis); chartBase();
    chart('repr', { type: 'doughnut', data: { labels: s.representatividad.map(function (x) { return x.sindicato; }), datasets: [{ data: s.representatividad.map(function (x) { return x.pct; }), backgroundColor: PAL, borderColor: '#0d1322' }] }, options: { plugins: { legend: { position: 'right', labels: { boxWidth: 12 } } } } });
    chart('afil', { type: 'line', data: { labels: s.afiliacion.map(function (x) { return x.anio; }), datasets: [
      { label: 'CCOO (miles)', data: s.afiliacion.map(function (x) { return x.ccoo; }), borderColor: COL.bad, backgroundColor: COL.bad, tension: .25, pointRadius: 2 },
      { label: 'UGT (miles)', data: s.afiliacion.map(function (x) { return x.ugt; }), borderColor: COL.blue, backgroundColor: COL.blue, tension: .25, pointRadius: 2 }] }, options: { interaction: { mode: 'index', intersect: false } } });
    chart('huelga', { type: 'bar', data: { labels: s.huelgas.map(function (x) { return x.anio; }), datasets: [{ label: 'Jornadas perdidas (miles)', data: s.huelgas.map(function (x) { return x.jornadas_perdidas_miles; }), backgroundColor: COL.orange }] }, options: { plugins: { legend: { display: false } } } });
    sindicatosExtra(s);
    $('#tb').innerHTML = s.tabla.map(function (x) { return '<tr><td>' + esc(x.sindicato) + '</td><td>' + esc(x.ambito) + '</td><td>' + n(x.afiliados_miles) + '</td><td>' + n(x.delegados_miles) + '</td><td>' + n(x.subvenciones_meur, 1) + '</td></tr>'; }).join('');
  }

  /* ================= Presupuestos ================= */
  function presupuestos(m) {
    GOB = m.gobiernos; var p = m.presupuestos; kpis(p.kpis); chartBase(); presupuestosExtra(p);
    chart('evo', { type: 'line', data: { labels: p.evolucion.map(function (x) { return x.anio + (x.prorrogado ? ' (prorr.)' : ''); }), datasets: [
      { label: 'Ingresos (mil M€)', data: p.evolucion.map(function (x) { return x.ingresos; }), borderColor: COL.ok, backgroundColor: COL.ok, tension: .25, pointRadius: 2 },
      { label: 'Gastos (mil M€)', data: p.evolucion.map(function (x) { return x.gastos; }), borderColor: COL.bad, backgroundColor: COL.bad, tension: .25, pointRadius: 2 }] }, options: { interaction: { mode: 'index', intersect: false } } });
    var pp = p.por_politica;
    chart('apil', { type: 'bar', data: { labels: pp.anios, datasets: pp.series.map(function (s, i) { return { label: s.politica, data: s.valores, backgroundColor: PAL[i % PAL.length] }; }) },
      options: { scales: { x: { stacked: true }, y: { stacked: true, title: { display: true, text: 'mil M€' } } }, plugins: { legend: { position: 'bottom', labels: { boxWidth: 10 } } } } });
    var act = p.actual, tot = act.reduce(function (a, x) { return a + x.meur; }, 0);
    $('#actual').innerHTML = act.map(function (x, i) { return '<div class="cmp" style="grid-template-columns:200px 1fr 90px"><small>' + esc(x.politica) + '</small><div class="bar"><i style="width:' + (x.meur / act[0].meur * 100) + '%;background:' + PAL[i % PAL.length] + '"></i></div><b>' + n(x.meur / tot * 100, 1) + ' %</b></div>'; }).join('');
    $('#tbp').innerHTML = p.evolucion.slice().reverse().map(function (x) { var s = x.ingresos - x.gastos; return '<tr><td>' + x.anio + '</td><td>' + n(x.ingresos) + '</td><td>' + n(x.gastos) + '</td><td class="' + cls(s) + '">' + sg(s) + '</td><td>' + (x.prorrogado ? '<span class="pill warn">Prorrogado</span>' : '<span class="pill">Aprobado</span>') + '</td></tr>'; }).join('');
  }

  /* ================= Ayudas ================= */
  function ayudas(m) {
    GOB = m.gobiernos; var a = m.ayudas; kpis(a.kpis); chartBase(); ayudasExtra(a);
    chart('dest', { type: 'doughnut', data: { labels: a.por_destinatario.map(function (x) { return x.destinatario; }), datasets: [{ data: a.por_destinatario.map(function (x) { return x.meur; }), backgroundColor: PAL, borderColor: '#0d1322' }] }, options: { plugins: { legend: { position: 'right', labels: { boxWidth: 12 } } } } });
    chart('org', { type: 'bar', data: { labels: a.por_organismo.map(function (x) { return x.organismo; }), datasets: [{ label: 'M€', data: a.por_organismo.map(function (x) { return x.meur; }), backgroundColor: COL.acc }] }, options: { indexAxis: 'y', plugins: { legend: { display: false } } } });
    chart('tipo', { type: 'bar', data: { labels: a.por_tipo.map(function (x) { return x.tipo; }), datasets: [{ label: 'Nº de líneas', data: a.por_tipo.map(function (x) { return x.n; }), backgroundColor: COL.blue }] }, options: { plugins: { legend: { display: false } } } });
    var dest = Array.from(new Set(a.convocatorias.map(function (c) { return c.destinatario; })));
    tabs('filtro', [['', 'Todas']].concat(dest.map(function (d) { return [d, d]; })), function (d) {
      $('#tb').innerHTML = a.convocatorias.filter(function (c) { return !d || c.destinatario === d; }).map(function (c) {
        var pc = c.estado === 'Abierta' ? 'ok' : c.estado === 'Cerrada' ? 'bad' : c.estado === 'Cierra pronto' ? 'warn' : '';
        return '<tr><td>' + esc(c.nombre) + '</td><td>' + esc(c.organismo) + '</td><td>' + esc(c.destinatario) + '</td><td>' + esc(c.cuantia) + '</td><td>' + esc(c.plazo) + '</td><td><span class="pill ' + pc + '">' + esc(c.estado) + '</span></td></tr>';
      }).join('');
    });
  }

  /* ================= Mapa base ================= */
  function mapaBase(id, geo) {
    var map = L.map(id, { zoomControl: true, attributionControl: false, zoomSnap: .25, minZoom: 4.5, scrollWheelZoom: false });
    var capa = L.geoJSON(geo, { style: { fillColor: '#1a2640', fillOpacity: 1, color: '#33456b', weight: .6 } }).addTo(map);
    map.fitBounds(capa.getBounds(), { padding: [10, 10] });
    L.rectangle(geo.canarias_caja, { color: '#2a3858', weight: 1, fill: false, dashArray: '4 4', interactive: false }).addTo(map);
    L.marker([geo.canarias_caja[0][0] - .35, geo.canarias_caja[0][1] + .1], { interactive: false, icon: L.divIcon({ className: '', html: '<span style="color:#5d6a86;font:10px Inter,sans-serif">Canarias</span>' }) }).addTo(map);
    setTimeout(function () { map.invalidateSize(); map.fitBounds(capa.getBounds(), { padding: [10, 10] }); }, 200);
    window.addEventListener('resize', function () { map.invalidateSize(); });
    return map;
  }

  /* ================= Mapa de sedes ================= */
  function sedes(sedesJ, geo) {
    var map = mapaBase('mapa', geo), capaE = L.layerGroup().addTo(map), capaF = L.layerGroup().addTo(map);
    var totE = 0, totF = 0, porCcaa = {};
    sedesJ.sedes.forEach(function (s) {
      var f = s.empresas.reduce(function (a, e) { return a + e.facturacion_meur; }, 0);
      totE += s.empresas.length; totF += s.fortunas.length;
      porCcaa[s.ccaa] = (porCcaa[s.ccaa] || 0) + f;
      var html = '<b>' + esc(s.municipio) + '</b><br>' + (s.empresas.length ? s.empresas.map(function (e) { return esc(e.nombre) + ' · ' + n(e.facturacion_meur) + ' M€'; }).join('<br>') : '') +
        (s.fortunas.length ? '<br><span style="color:#60a5fa">Fortunas:</span> ' + s.fortunas.map(function (e) { return esc(e.nombre) + ' (' + n(e.total_meur / 1000, 1) + ' mil M€)'; }).join('; ') : '');
      if (s.empresas.length) {
        L.circleMarker([s.lat, s.lon], { radius: 4 + Math.sqrt(f) / 40, color: '#2a1c02', weight: 1, fillColor: COL.acc, fillOpacity: .75 }).bindPopup(html).bindTooltip(esc(s.municipio) + ': ' + s.empresas.length + ' empresa' + (s.empresas.length > 1 ? 's' : ''), { className: 'tip' }).addTo(capaE);
      }
      if (s.fortunas.length) {
        var tf = s.fortunas.reduce(function (a, x) { return a + x.total_meur; }, 0);
        L.circleMarker([s.lat - .18, s.lon + .2], { radius: 4 + Math.sqrt(tf) / 25, color: '#06182f', weight: 1, fillColor: COL.blue, fillOpacity: .8 }).bindPopup(html).bindTooltip(esc(s.municipio) + ': ' + s.fortunas.length + ' fortuna' + (s.fortunas.length > 1 ? 's' : ''), { className: 'tip' }).addTo(capaF);
      }
    });
    tabs('capas', [['ambas', 'Empresas y fortunas'], ['e', 'Solo empresas'], ['f', 'Solo fortunas']], function (v) {
      if (v === 'f') map.removeLayer(capaE); else if (!map.hasLayer(capaE)) capaE.addTo(map);
      if (v === 'e') map.removeLayer(capaF); else if (!map.hasLayer(capaF)) capaF.addTo(map);
    });
    var tot = Object.keys(porCcaa).reduce(function (a, k) { return a + porCcaa[k]; }, 0);
    kpis([{ etiqueta: 'Municipios con sede', valor: String(sedesJ.sedes.length), nota: 'Maqueta' }, { etiqueta: 'Empresas ubicadas', valor: String(totE), nota: 'Del ranking de Empresas' },
          { etiqueta: 'Fortunas ubicadas', valor: String(totF), nota: 'Por la sede de su principal participación' }, { etiqueta: 'Comunidad con más facturación', valor: Object.keys(porCcaa).sort(function (a, b) { return porCcaa[b] - porCcaa[a]; })[0], nota: n(Math.max.apply(null, Object.values(porCcaa)) / tot * 100, 0) + ' % del total ubicado' }]);
    var orden = Object.keys(porCcaa).sort(function (a, b) { return porCcaa[b] - porCcaa[a]; });
    $('#ccaa').innerHTML = orden.map(function (k) { return '<div class="cmp" style="grid-template-columns:150px 1fr 90px"><small>' + esc(k) + '</small><div class="bar"><i style="width:' + (porCcaa[k] / porCcaa[orden[0]] * 100) + '%"></i></div><b>' + n(porCcaa[k] / 1000, 0) + ' mil M€</b></div>'; }).join('');
    $('#muni').innerHTML = sedesJ.sedes.map(function (s) { return '<li><span>' + esc(s.municipio) + '</span><span>' + s.empresas.length + ' emp. · ' + s.fortunas.length + ' fort.</span></li>'; }).join('');
  }

  /* ================= Territorios ================= */
  var METRICAS = {
    aportacion_pct: { t: 'Aportación al conjunto (% de los ingresos)', f: function (v) { return n(v, 1) + ' %'; }, div: false },
    ingresos_meur: { t: 'Ingresos (M€)', f: function (v) { return n(v) + ' M€'; }, div: false },
    gasto_meur: { t: 'Gasto (M€)', f: function (v) { return n(v) + ' M€'; }, div: false },
    saldo_meur: { t: 'Saldo: aporta (+) o recibe (−) (M€)', f: function (v) { return sg(v) + ' M€'; }, div: true },
    ingresos_pc: { t: 'Ingresos por habitante (€)', f: function (v) { return n(v) + ' €'; }, div: false },
    gasto_pc: { t: 'Gasto por habitante (€)', f: function (v) { return n(v) + ' €'; }, div: false },
    deuda_pct_pib: { t: 'Deuda regional (% del PIB)', f: function (v) { return n(v, 1) + ' %'; }, div: false },
    deuda_meur: { t: 'Deuda en euros (M€)', f: function (v) { return n(v) + ' M€'; }, div: false },
    deuda_pc: { t: 'Deuda por habitante (€)', f: function (v) { return n(v) + ' €'; }, div: false }
  };
  function territorios(m, geo) {
    var T = m.territorios, por = {}; T.ccaa.forEach(function (c) { por[c.ccaa] = c; });
    var map = mapaBase('mapa', geo), capa, sel = null, met = 'saldo_meur';
    function escala(v, mn, mx, div) {
      if (div) { var a = Math.max(Math.abs(mn), Math.abs(mx)), t = Math.pow(Math.abs(v) / a, .6); return v >= 0 ? mezcla('#2f3d5e', '#34d399', t) : mezcla('#2f3d5e', '#f87171', t); }
      return mezcla('#2f3d5e', '#f5b942', Math.pow((v - mn) / (mx - mn || 1), .75));
    }
    function pinta() {
      var M = METRICAS[met], vals = T.ccaa.map(function (c) { return c[met]; }), mn = Math.min.apply(null, vals), mx = Math.max.apply(null, vals);
      if (capa) map.removeLayer(capa);
      capa = L.geoJSON(geo, {
        style: function (f) { var c = por[f.properties.ccaa]; return { fillColor: escala(c[met], mn, mx, M.div), fillOpacity: 1, color: sel === f.properties.ccaa ? '#ffffff' : '#0a0f1c', weight: sel === f.properties.ccaa ? 1.6 : .5 }; },
        onEachFeature: function (f, l) {
          var c = por[f.properties.ccaa];
          l.bindTooltip('<b>' + esc(c.corto) + '</b><br>' + esc(M.t.split(' (')[0]) + ': ' + M.f(c[met]), { sticky: true, className: 'tip' });
          l.on('click', function () { sel = f.properties.ccaa; pinta(); detalle(c); });
        }
      }).addTo(map);
      var g = M.div ? 'linear-gradient(90deg,#f87171,#2f3d5e,#34d399)' : 'linear-gradient(90deg,#2f3d5e,#f5b942)';
      $('#leyenda').innerHTML = '<b style="color:#e8ebf3">' + esc(M.t) + '</b><div class="esc" style="background:' + g + '"></div><div class="rng"><span>' + M.f(mn) + '</span><span>' + M.f(mx) + '</span></div>';
      barras();
    }
    function barras() {
      var M = METRICAS[met], l = T.ccaa.slice().sort(function (a, b) { return b[met] - a[met]; });
      chart('rank', { type: 'bar', data: { labels: l.map(function (c) { return c.corto; }), datasets: [{ data: l.map(function (c) { return c[met]; }), backgroundColor: l.map(function (c) { return M.div ? (c[met] >= 0 ? COL.ok : COL.bad) : COL.acc; }) }] },
        options: { indexAxis: 'y', plugins: { legend: { display: false }, tooltip: { callbacks: { label: function (ctx) { return M.f(ctx.parsed.x); } } } } } });
    }
    function detalle(c) {
      $('#det').innerHTML = '<h3>' + esc(c.ccaa) + '</h3><dl><dt>Población</dt><dd>' + n(c.poblacion_miles) + ' mil</dd><dt>Ingresos</dt><dd>' + n(c.ingresos_meur) + ' M€</dd><dt>Gasto</dt><dd>' + n(c.gasto_meur) + ' M€</dd>' +
        '<dt>Saldo</dt><dd class="' + cls(c.saldo_meur) + '">' + sg(c.saldo_meur) + ' M€</dd><dt>Aporta al conjunto</dt><dd>' + n(c.aportacion_pct, 1) + ' %</dd><dt>Recibe del conjunto</dt><dd>' + n(c.recepcion_pct, 1) + ' %</dd><dt>Ingresos por habitante</dt><dd>' + n(c.ingresos_pc) + ' €</dd><dt>Gasto por habitante</dt><dd>' + n(c.gasto_pc) + ' €</dd><dt>Deuda</dt><dd>' + n(c.deuda_meur) + ' M€ (' + n(c.deuda_pct_pib, 1) + ' % del PIB)</dd><dt>Deuda por habitante</dt><dd>' + n(c.deuda_pc) + ' €</dd></dl>';
      chart('pol', { type: 'doughnut', data: { labels: c.gasto_por_politica.map(function (x) { return x.politica; }), datasets: [{ data: c.gasto_por_politica.map(function (x) { return x.meur; }), backgroundColor: PAL, borderColor: '#0d1322' }] }, options: { plugins: { legend: { position: 'right', labels: { boxWidth: 10, font: { size: 10 } } } } } });
    }
    chartBase();
    var top = T.ccaa.slice().sort(function (a, b) { return b.saldo_meur - a.saldo_meur; });
    kpis([{ etiqueta: 'Ingresos del conjunto', valor: n(T.total_ingresos_meur / 1000) + ' mil M€', nota: 'Suma de comunidades · muestra' }, { etiqueta: 'Gasto del conjunto', valor: n(T.total_gasto_meur / 1000) + ' mil M€', nota: 'Suma de comunidades · muestra' },
          { etiqueta: 'Más aporta (saldo)', valor: top[0].corto, nota: sg(top[0].saldo_meur) + ' M€' }, { etiqueta: 'Más recibe (saldo)', valor: top[top.length - 1].corto, nota: sg(top[top.length - 1].saldo_meur) + ' M€' }]);
    tabs('metricas', Object.keys(METRICAS).map(function (k) { return [k, METRICAS[k].t.split(' (')[0]]; }), function (k) { met = k; pinta(); }, 3);
    detalle(por['Comunidad de Madrid']);
  }

  /* ================= Trabajadores ================= */
  window.trabajadoresPage = function (t) {
    GOB = t.gobiernos || { gobiernos: [] }; var g = (t && t.gobiernos) ? t : arguments[0]; GOB = (g && g.gobiernos) ? g.gobiernos : []; chartBase(); kpis(t.kpis); chartBase();
    chartG('evoCotizantes', { type: 'area', data: { labels: t.evolucion.map(function (x) { return x.anio; }), datasets: [
      { label: 'Régimen General', data: t.evolucion.map(function (x) { return x.asalariados; }), borderColor: COL.ok, backgroundColor: 'rgba(52,211,153,.2)', fill: true, tension: .25 },
      { label: 'Autónomos', data: t.evolucion.map(function (x) { return x.autonomos; }), borderColor: COL.acc, backgroundColor: 'rgba(245,185,66,.2)', fill: true, tension: .25 },
      { label: 'Empleadas de hogar', data: t.evolucion.map(function (x) { return x.hogar; }), borderColor: COL.blue, backgroundColor: 'rgba(96,165,250,.1)', fill: true, tension: .25 },
      { label: 'Régimen agrario', data: t.evolucion.map(function (x) { return x.agrario; }), borderColor: COL.orange, backgroundColor: 'rgba(251,146,60,.1)', fill: true, tension: .25 }] },
      options: { interaction: { mode: 'index', intersect: false }, scales: { x: { stacked: true }, y: { stacked: true, title: { display: true, text: 'millones de cotizantes' } } }, plugins: { legend: { position: 'bottom', labels: { boxWidth: 10 } } } } });
    leyendaGob('gobleg', 2004);
    $('#regimenes').innerHTML = t.regimenes.map(function (r) { return fila([r.regimen, n(r.cotizantes_miles), n(r.pct, 1) + ' %', '<span class="' + cls(r.cambio_yoy) + '">' + sg(r.cambio_yoy, 2) + ' %</span>']); }).join('');
    chart('porSector', { type: 'doughnut', data: { labels: t.por_sector.map(function (x) { return x.sector; }), datasets: [{ data: t.por_sector.map(function (x) { return x.pct; }), backgroundColor: PAL, borderColor: '#0d1322' }] }, options: { plugins: { legend: { position: 'right', labels: { boxWidth: 12 } } } } });
  };

  /* ================= Inmigración ================= */
  window.inmigracionPage = function (i, geo) {
    GOB = i.gobiernos || { gobiernos: [] }; var g = (i && i.gobiernos) ? i : arguments[0]; GOB = (g && g.gobiernos) ? g.gobiernos : []; chartBase(); kpis(i.kpis); chartBase();
    chartG('evoOrigen', { type: 'area', data: { labels: i.evolucion_origen.map(function (x) { return x.anio; }), datasets: [
      { label: 'UE', data: i.evolucion_origen.map(function (x) { return x.ue; }), borderColor: COL.blue, backgroundColor: 'rgba(96,165,250,.2)', fill: true, tension: .25 },
      { label: 'América Latina', data: i.evolucion_origen.map(function (x) { return x.latino; }), borderColor: COL.ok, backgroundColor: 'rgba(52,211,153,.2)', fill: true, tension: .25 },
      { label: 'África', data: i.evolucion_origen.map(function (x) { return x.africa; }), borderColor: COL.orange, backgroundColor: 'rgba(251,146,60,.2)', fill: true, tension: .25 },
      { label: 'Asia', data: i.evolucion_origen.map(function (x) { return x.asia; }), borderColor: COL.violet, backgroundColor: 'rgba(167,139,250,.2)', fill: true, tension: .25 },
      { label: 'Otros', data: i.evolucion_origen.map(function (x) { return x.otros; }), borderColor: COL.cyan, backgroundColor: 'rgba(34,211,238,.1)', fill: true, tension: .25 }] },
      options: { interaction: { mode: 'index', intersect: false }, scales: { x: { stacked: true }, y: { stacked: true, title: { display: true, text: 'miles de personas' } } }, plugins: { legend: { position: 'bottom', labels: { boxWidth: 10 } } } } });
    chartG('evoCotizantesMig', { type: 'bar', data: { labels: i.evolucion_cotizantes.map(function (x) { return x.anio; }), datasets: [
      { label: 'UE', data: i.evolucion_cotizantes.map(function (x) { return x.ue; }), backgroundColor: COL.blue },
      { label: 'América Latina', data: i.evolucion_cotizantes.map(function (x) { return x.latino; }), backgroundColor: COL.ok },
      { label: 'África', data: i.evolucion_cotizantes.map(function (x) { return x.africa; }), backgroundColor: COL.orange },
      { label: 'Asia', data: i.evolucion_cotizantes.map(function (x) { return x.asia; }), backgroundColor: COL.violet },
      { label: 'Otros', data: i.evolucion_cotizantes.map(function (x) { return x.otros; }), backgroundColor: COL.cyan }] },
      options: { scales: { x: { stacked: true }, y: { stacked: true, title: { display: true, text: 'miles de cotizantes' } } }, plugins: { legend: { position: 'bottom', labels: { boxWidth: 10 } } } } });
    leyendaGob('gobleg', 2004);
    $('#paisesOrigen').innerHTML = i.paises_origen.map(function (p) { return fila([esc(p.pais), n(p.poblacion), n(p.pct, 1) + ' %', n(p.cotizantes)]); }).join('');
    var ORÍGENES = { ue: '#60a5fa', latino: '#34d399', africa: '#fb923c', asia: '#a78bfa', otros: '#8e9ab3' };
    var map = mapaBase('mapaMigrantes', geo);
    if (geo && i.distribucion_ccaa) {
      var ccaaMap = {}, maxDens = 0;
      i.distribucion_ccaa.forEach(function (d) { ccaaMap[d.ccaa] = d; if (d.densidad_pct > maxDens) maxDens = d.densidad_pct; });
      L.geoJSON(geo, {
        style: function (f) {
          var d = ccaaMap[f.properties.ccaa];
          if (!d) return { fillColor: '#1a2640', fillOpacity: 1, color: '#33456b', weight: .6 };
          var base = ORÍGENES[d.origen_dominante] || ORÍGENES.otros;
          var sat = Math.pow((d.densidad_pct / maxDens), .6);
          var c = hex(base); var b = [45, 61, 94];
          var r = Math.round(b[0] + (c[0] - b[0]) * sat);
          var g = Math.round(b[1] + (c[1] - b[1]) * sat);
          var bl = Math.round(b[2] + (c[2] - b[2]) * sat);
          return { fillColor: 'rgb(' + r + ',' + g + ',' + bl + ')', fillOpacity: 1, color: '#33456b', weight: .6 };
        },
        onEachFeature: function (f, l) {
          var d = ccaaMap[f.properties.ccaa];
          if (d) l.bindTooltip('<b>' + esc(d.ccaa) + '</b><br><span style="color:' + ORÍGENES[d.origen_dominante] + '">Origen: ' + esc(d.origen_etiqueta) + '</span><br>' + n(d.densidad_pct, 1) + ' % población migrante', { sticky: true, className: 'tip' });
        }
      }).addTo(map);
      L.rectangle(geo.canarias_caja, { color: '#2a3858', weight: 1, fill: false, dashArray: '4 4', interactive: false }).addTo(map);
      L.marker([geo.canarias_caja[0][0] - .35, geo.canarias_caja[0][1] + .1], { interactive: false, icon: L.divIcon({ className: '', html: '<span style="color:#5d6a86;font:10px Inter,sans-serif">Canarias</span>' }) }).addTo(map);
    }
    $('#aportacionFiscal').innerHTML = i.aportacion_fiscal.map(function (a) { return fila([esc(a.concepto), n(a.meur_año) + ' M€', n(a.pct_pib, 2) + ' %']); }).join('');
    $('#ayudasRecibidas').innerHTML = i.ayudas_sociales.map(function (a) { return fila([esc(a.tipo), n(a.meur_año) + ' M€', n(a.beneficiarios_miles) + ' mil']); }).join('');
  };

  /* ================= Economía Sumergida ================= */
  window.economiaSumergidaPage = function (es) {
    GOB = es.gobiernos || { gobiernos: [] }; var g = (es && es.gobiernos) ? es : arguments[1] || { gobiernos: [] }; GOB = (g && g.gobiernos) ? g.gobiernos : []; chartBase(); kpis(es.kpis);
    chartG('evoDineroIlicito', { data: { labels: es.evolucion.map(function (x) { return x.anio; }), datasets: [
      { type: 'bar', label: 'Dinero ilícito (mil M€)', data: es.evolucion.map(function (x) { return x.ilicito_meur / 1000; }), backgroundColor: 'rgba(248,113,113,.6)', yAxisID: 'y' },
      { type: 'line', label: '% del PIB', data: es.evolucion.map(function (x) { return x.pct_pib; }), borderColor: COL.bad, backgroundColor: COL.bad, tension: .25, pointRadius: 1.5, yAxisID: 'y1' }] },
      options: { interaction: { mode: 'index', intersect: false }, scales: { y: { position: 'left', title: { display: true, text: 'mil M€' } }, y1: { position: 'right', grid: { drawOnChartArea: false }, title: { display: true, text: '% del PIB' } } }, plugins: { legend: { position: 'bottom', labels: { boxWidth: 10 } } } } });
    leyendaGob('gobleg', 2004);
    chart('desglose', { type: 'doughnut', data: { labels: es.desglose.map(function (x) { return x.tipo; }), datasets: [{ data: es.desglose.map(function (x) { return x.pct; }), backgroundColor: PAL, borderColor: '#0d1322' }] }, options: { plugins: { legend: { position: 'right', labels: { boxWidth: 12, font: { size: 10 } } } } } });
    chartG('transido', { data: { labels: es.transido.map(function (x) { return x.anio; }), datasets: [
      { type: 'bar', label: 'Se queda en España (mil M€)', data: es.transido.map(function (x) { return x.queda_meur / 1000; }), backgroundColor: 'rgba(52,211,153,.6)', stack: 'a', yAxisID: 'y' },
      { type: 'bar', label: 'Sale del país / tránsido (mil M€)', data: es.transido.map(function (x) { return x.sale_meur / 1000; }), backgroundColor: 'rgba(248,113,113,.6)', stack: 'a', yAxisID: 'y' }] },
      options: { interaction: { mode: 'index', intersect: false }, scales: { x: { stacked: true }, y: { stacked: true, position: 'left', title: { display: true, text: 'mil M€' } } }, plugins: { legend: { position: 'bottom', labels: { boxWidth: 10 } } } } });
    $('#comparativa').innerHTML = es.comparativa.map(function (c) { return fila([esc(c.pais), n(c.pct_min, 1) + '–' + n(c.pct_max, 1) + ' %', c.meur === '–' ? '–' : n(c.meur)]); }).join('');
    $('#tipos').innerHTML = es.tipos.map(function (t) { return fila([esc(t.tipo), n(t.meur), n(t.pct, 1) + ' %', n(t.sale_pct) + ' %']); }).join('');
    $('#regiones').innerHTML = es.regiones.map(function (r) { return fila([esc(r.ccaa), n(r.ilicito_meur), n(r.pct_poblacion, 1) + ' %']); }).join('');
  };

  /* ================= Energía ================= */
  window.energiaPage = function (e) {
    GOB = e.gobiernos || { gobiernos: [] }; var g = (e && e.gobiernos) ? e : arguments[1] || { gobiernos: [] }; GOB = (g && g.gobiernos) ? g.gobiernos : []; chartBase(); kpis(e.kpis);
    chart('mix', { type: 'doughnut', data: { labels: e.mix.map(function (x) { return x.fuente; }), datasets: [{ data: e.mix.map(function (x) { return x.pct; }), backgroundColor: PAL, borderColor: '#0d1322' }] }, options: { plugins: { legend: { position: 'right', labels: { boxWidth: 12 } } } } });
    chartG('renovables', { type: 'line', data: { labels: e.renovables.map(function (x) { return x.anio; }), datasets: [{ label: 'Energía renovable (%)', data: e.renovables.map(function (x) { return x.pct; }), borderColor: COL.ok, backgroundColor: 'rgba(52,211,153,.15)', fill: true, tension: .25, pointRadius: 1.5 }] },
      options: { interaction: { mode: 'index', intersect: false }, plugins: { legend: { display: false } }, scales: { y: { title: { display: true, text: '% de la energía total' } } } } });
    chartG('independencia', { data: { labels: e.independencia.map(function (x) { return x.anio; }), datasets: [
      { type: 'line', label: 'Independencia energética (%)', data: e.independencia.map(function (x) { return x.independencia_pct; }), borderColor: COL.ok, backgroundColor: COL.ok, tension: .25, pointRadius: 1.5, yAxisID: 'y', order: 1 },
      { type: 'bar', label: 'Precio electricidad (€/MWh)', data: e.independencia.map(function (x) { return x.precio_electricidad; }), backgroundColor: 'rgba(96,165,250,.5)', yAxisID: 'y1', order: 2 },
      { type: 'bar', label: 'Precio gas (€/MWh)', data: e.independencia.map(function (x) { return x.precio_gas; }), backgroundColor: 'rgba(251,146,60,.5)', yAxisID: 'y1', order: 2 }] },
      options: { interaction: { mode: 'index', intersect: false }, scales: { y: { position: 'left', title: { display: true, text: 'Independencia (%)' } }, y1: { position: 'right', grid: { drawOnChartArea: false }, title: { display: true, text: 'Precio energético (€/MWh)' } } }, plugins: { legend: { position: 'bottom', labels: { boxWidth: 10 } } } } });
    leyendaGob('gobleg', 2004);
    $('#produccion').innerHTML = e.produccion.map(function (p) { return fila([esc(p.fuente), n(p.gwh), n(p.pct, 1) + ' %', '<span class="' + cls(p.cambio_yoy) + '">' + sg(p.cambio_yoy, 1) + ' %</span>']); }).join('');
    $('#preciosccaa').innerHTML = e.precios_ccaa.map(function (c) { return fila([esc(c.ccaa), n(c.precio_mwh), '<span class="' + cls(c.cambio_yoy) + '">+' + n(c.cambio_yoy, 1) + ' %</span>']); }).join('');
    var E = e.emisiones; chart('emisiones', { type: 'bar', data: { labels: E.map(function (x) { return x.anio; }), datasets: [
      { label: 'Electricidad', data: E.map(function (x) { return x.electricity; }), backgroundColor: COL.blue },
      { label: 'Transporte', data: E.map(function (x) { return x.transport; }), backgroundColor: COL.ok },
      { label: 'Industria', data: E.map(function (x) { return x.industry; }), backgroundColor: COL.orange },
      { label: 'Calefacción', data: E.map(function (x) { return x.heating; }), backgroundColor: COL.bad },
      { label: 'Otro', data: E.map(function (x) { return x.other; }), backgroundColor: COL.mut }] },
      options: { scales: { x: { stacked: true }, y: { stacked: true, title: { display: true, text: 'MtCO₂e' } } }, plugins: { legend: { position: 'bottom', labels: { boxWidth: 10 } } } } });
  };

  /* ================= Vivienda ================= */
  window.viviendaPage = function (v, geo) {
    GOB = v.gobiernos || { gobiernos: [] }; var g = (v && v.gobiernos) ? v : (arguments[2] || { gobiernos: [] }); GOB = (g && g.gobiernos) ? g.gobiernos : []; chartBase(); kpis(v.kpis);
    chartG('evoPrecio', { type: 'line', data: { labels: v.evolucion.map(function (x) { return x.anio; }), datasets: [{ label: 'Precio medio (€/m²)', data: v.evolucion.map(function (x) { return x.precio_m2; }), borderColor: COL.acc, backgroundColor: 'rgba(245,185,66,.15)', fill: true, tension: .25, pointRadius: 1.5 }] },
      options: { interaction: { mode: 'index', intersect: false }, plugins: { legend: { display: false } }, scales: { y: { title: { display: true, text: '€/m²' } } } } });
    leyendaGob('gobleg', 2004);
    var map = mapaBase('mapaPrecio', geo), ccaaMap = {}; v.por_ccaa.forEach(function (c) { ccaaMap[c.ccaa] = c; });
    var preciosArr = v.por_ccaa.map(function (c) { return c.precio_m2; }), mnP = Math.min.apply(null, preciosArr), mxP = Math.max.apply(null, preciosArr);
    if (geo) {
      var capa = L.geoJSON(geo, {
        style: function (f) { var c = ccaaMap[f.properties.ccaa]; return { fillColor: c ? mezcla('#2f3d5e', '#f5b942', (c.precio_m2 - mnP) / (mxP - mnP || 1)) : '#1a2640', fillOpacity: 1, color: '#33456b', weight: .6 }; },
        onEachFeature: function (f, l) {
          var c = ccaaMap[f.properties.ccaa];
          if (c) l.bindTooltip('<b>' + esc(c.ccaa) + '</b><br>' + n(c.precio_m2) + ' €/m² · +' + n(c.cambio_yoy, 1) + ' %', { sticky: true, className: 'tip' });
        }
      }).addTo(map);
      L.rectangle(geo.canarias_caja, { color: '#2a3858', weight: 1, fill: false, dashArray: '4 4', interactive: false }).addTo(map);
      L.marker([geo.canarias_caja[0][0] - .35, geo.canarias_caja[0][1] + .1], { interactive: false, icon: L.divIcon({ className: '', html: '<span style="color:#5d6a86;font:10px Inter,sans-serif">Canarias</span>' }) }).addTo(map);
    }
    chartG('hipotecas', { data: { labels: v.hipotecas.map(function (x) { return x.anio; }), datasets: [
      { type: 'bar', label: 'Hipotecas nuevas (miles)', data: v.hipotecas.map(function (x) { return x.hipotecas_miles; }), backgroundColor: 'rgba(96,165,250,.7)', yAxisID: 'y' },
      { type: 'line', label: 'Precio medio (€/m²)', data: v.hipotecas.map(function (x) { return x.precio_m2; }), borderColor: COL.acc, backgroundColor: COL.acc, tension: .25, pointRadius: 1.5, yAxisID: 'y1' }] },
      options: { interaction: { mode: 'index', intersect: false }, scales: { y: { position: 'left', title: { display: true, text: 'miles de hipotecas' } }, y1: { position: 'right', grid: { drawOnChartArea: false }, title: { display: true, text: '€/m²' } } }, plugins: { legend: { position: 'bottom', labels: { boxWidth: 10 } } } } });
    chart('ocupacion', { type: 'bar', data: { labels: v.ocupacion.map(function (x) { return x.ccaa; }), datasets: [{ label: 'Ocupación (%)', data: v.ocupacion.map(function (x) { return x.ocupacion; }), backgroundColor: COL.ok }] }, options: { indexAxis: 'y', plugins: { legend: { display: false } } } });
    $('#tipos').innerHTML = v.tipos.map(function (t) { return fila([esc(t.tipo), n(t.transacciones_miles), n(t.pct, 1) + ' %', n(t.precio_m2)]); }).join('');
    var top10 = v.por_ccaa.slice().sort(function (a, b) { return b.precio_m2 - a.precio_m2; }).slice(0, 10);
    $('#ccaaTop').innerHTML = top10.map(function (c) { return fila([esc(c.ccaa), n(c.precio_m2), '<span class="' + cls(c.cambio_yoy) + '">+' + n(c.cambio_yoy, 1) + ' %</span>', n(c.transacciones_miles)]); }).join('');
  };

  /* ================= SMI ================= */
  window.smiPage = function (s) {
    GOB = s.gobiernos || { gobiernos: [] }; var g = (s && s.gobiernos) ? s : arguments[0]; GOB = (g && g.gobiernos) ? g.gobiernos : []; chartBase(); kpis(s.kpis);
    chartG('evolucionSMI', { type: 'line', data: { labels: s.evolucion.map(function (x) { return x.anio; }), datasets: [
      { label: 'SMI (€/mes)', data: s.evolucion.map(function (x) { return x.smi; }), borderColor: COL.acc, backgroundColor: 'rgba(245,185,66,.15)', fill: true, tension: .25, pointRadius: 1.5, yAxisID: 'y' },
      { label: 'Salario medio (€/mes)', data: s.evolucion.map(function (x) { return x.media; }), borderColor: COL.blue, backgroundColor: COL.blue, borderDash: [4, 3], tension: .25, pointRadius: 0, yAxisID: 'y' }] },
      options: { interaction: { mode: 'index', intersect: false }, scales: { y: { title: { display: true, text: '€/mes' } } }, plugins: { legend: { position: 'bottom', labels: { boxWidth: 10 } } } } });
    leyendaGob('gobleg', 2004);
    chartG('smiVsMedia', { type: 'line', data: { labels: s.evolucion.map(function (x) { return x.anio; }), datasets: [
      { label: 'SMI (€/mes)', data: s.evolucion.map(function (x) { return x.smi; }), borderColor: COL.acc, backgroundColor: 'rgba(245,185,66,.2)', fill: true, tension: .25, pointRadius: 2, yAxisID: 'y' },
      { label: 'Salario medio (€/mes)', data: s.evolucion.map(function (x) { return x.media; }), borderColor: COL.blue, backgroundColor: COL.blue, tension: .25, pointRadius: 2, yAxisID: 'y' }] },
      options: { interaction: { mode: 'index', intersect: false }, scales: { y: { title: { display: true, text: '€/mes' } } }, plugins: { legend: { position: 'bottom', labels: { boxWidth: 10 } } } } });
    chart('pctSalario', { type: 'line', data: { labels: s.evolucion.map(function (x) { return x.anio; }), datasets: [{ label: 'SMI como % del salario medio', data: s.evolucion.map(function (x) { return x.pct; }), borderColor: COL.ok, backgroundColor: 'rgba(52,211,153,.15)', fill: true, tension: .25, pointRadius: 2 }] },
      options: { interaction: { mode: 'index', intersect: false }, plugins: { legend: { display: false } }, scales: { y: { max: 100, title: { display: true, text: '%' } } } } });
    $('#comparativaInt').innerHTML = s.comparativa.map(function (c) { return fila([esc(c.pais), n(c.smi), n(c.pct_media, 1) + ' %', n(c.indice === '–' ? 0 : c.indice) + (c.indice === '–' ? '' : ' (referencia: ES=100)')]); }).join('');
    $('#historico').innerHTML = s.historico.map(function (h) { return fila([String(h.anio), n(h.smi_mensual) + ' €', n(h.smi_anual) + ' €', '<span class="' + cls(h.cambio_yoy) + '">' + (h.cambio_yoy >= 0 ? '+' : '') + n(h.cambio_yoy, 1) + ' %</span>', n(h.inflacion, 1) + ' %']); }).join('');
    $('#poderAdquisitivo').innerHTML = s.poder_adquisitivo.map(function (p) { return fila([esc(p.producto), n(p.horas_2026, 2) + ' h', p.cambio_vs_2020]); }).join('');
  };

  /* ================= Arranque ================= */
  var page = document.body.getAttribute('data-page');
  var D = '/brujula/data/maquetas/';
  if ($('#largoplazo')) get(D + 'muestra.json').then(inicioLargo).catch(function () {});  // sección de muestra dentro del panel inicial
  var cargas = { pensiones: ['muestra'], sindicatos: ['muestra'], presupuestos: ['muestra'], ayudas: ['muestra'], 'mapa-sedes': ['sedes', 'espana'], territorios: ['muestra', 'espana'], trabajadores: ['muestra'], inmigracion: ['muestra', 'espana'], 'economia-sumergida': ['muestra'], energia: ['muestra'], vivienda: ['muestra', 'espana'], smi: ['muestra'] }[page] || [];
  var nombres = { muestra: 'muestra.json', sedes: 'sedes.json', espana: 'espana.geojson' };
  Promise.all(cargas.map(function (k) { return get(D + nombres[k]); })).then(function (d) {
    if (page === 'pensiones') pensiones(d[0]); else if (page === 'sindicatos') sindicatos(d[0]); else if (page === 'presupuestos') presupuestos(d[0]);
    else if (page === 'ayudas') ayudas(d[0]); else if (page === 'mapa-sedes') { chartBase(); sedes(d[0], d[1]); } else if (page === 'territorios') territorios(d[0], d[1]);
    else if (page === 'trabajadores') window.trabajadoresPage(d[0]); else if (page === 'inmigracion') window.inmigracionPage(d[0], d[1]); else if (page === 'economia-sumergida') window.economiaSumergidaPage(d[0]); else if (page === 'energia') window.energiaPage(d[0]); else if (page === 'vivienda') window.viviendaPage(d[0], d[1]);
  }).catch(function (e) { var m = $('#err'); if (m) { m.hidden = false; m.textContent = 'No se pudieron cargar los datos: ' + e.message; } });
})();
