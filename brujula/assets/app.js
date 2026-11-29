/* Brújula: lógica de los paneles. Lee /brujula/data/*.json y pinta según <body data-page="..."> */
(function () {
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var NF = {};
  function n(v, d) {
    if (v === null || v === undefined || isNaN(v)) return '–';
    d = d === undefined ? 2 : d;
    NF[d] = NF[d] || new Intl.NumberFormat('es-ES', { minimumFractionDigits: d, maximumFractionDigits: d });
    return NF[d].format(v);
  }
  function sg(v, d) { return (v > 0 ? '+' : '') + n(v, d); }
  function cls(v) { return v > 0 ? 'up' : v < 0 ? 'dn' : 'fl'; }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function get(u) { return fetch(u).then(function (r) { return r.json(); }); }
  var COL = { acc: '#f5b942', blue: '#60a5fa', ok: '#34d399', bad: '#f87171', mut: '#8e9ab3', line: '#1c2740' };

  function chartBase() {
    if (!window.Chart) return;
    Chart.defaults.color = COL.mut; Chart.defaults.font.family = 'Inter, system-ui, sans-serif';
    Chart.defaults.borderColor = COL.line;
  }
  function lineChart(el, labels, sets, opts) {
    return new Chart(el, {
      type: 'line',
      data: { labels: labels, datasets: sets.map(function (s) { return { label: s.label, data: s.data, borderColor: s.color, backgroundColor: s.color, borderWidth: 2, pointRadius: 2, tension: .25, spanGaps: true }; }) },
      options: Object.assign({ maintainAspectRatio: false, interaction: { mode: 'index', intersect: false }, plugins: { legend: { display: sets.length > 1 } } }, opts || {})
    });
  }
  function spark(vals, w, h, color) {
    if (!vals || vals.length < 2) return '';
    var mn = Math.min.apply(null, vals), mx = Math.max.apply(null, vals), r = mx - mn || 1;
    var p = vals.map(function (v, i) { return (i / (vals.length - 1) * w).toFixed(1) + ',' + (h - 2 - (v - mn) / r * (h - 4)).toFixed(1); }).join(' ');
    return '<svg width="' + w + '" height="' + h + '" viewBox="0 0 ' + w + ' ' + h + '" aria-hidden="true"><polyline fill="none" stroke="' + color + '" stroke-width="1.5" points="' + p + '"/></svg>';
  }
  function fmtInd(i) { return n(i.currentValue, i.unit === 'pb' ? 0 : 2) + (i.unit === '%' ? ' %' : ' ' + i.unit); }

  /* ---------- Panel ---------- */
  function panel(macro, ibex) {
    var kp = '';
    macro.indicadores.forEach(function (i) {
      var bueno = i.id === 'ipc' || i.id === 'prima' || i.id === 'paro' ? i.change < 0 : i.id === 'pib' ? i.change > 0 : null;
      var c = i.change === 0 ? 'fl' : bueno === null ? 'fl' : bueno ? 'up' : 'dn';
      kp += '<a class="kpi" href="/brujula/fichas/indicador/' + i.slug + '/"><span>' + esc(i.title) + '</span><b>' + fmtInd(i) + '</b><small class="' + c + '">' + sg(i.change, i.unit === 'pb' ? 0 : 2) + ' · ' + esc(i.changeLabel) + '</small></a>';
    });
    var ix = ibex.indice;
    kp += '<a class="kpi" href="/brujula/ibex/"><span>IBEX 35</span><b>' + n(ix.precio, 0) + '</b><small class="' + cls(ix.d1) + '">' + sg(ix.d1) + ' % hoy · ' + sg(ix.ytd, 1) + ' % en el año</small></a>';
    $('#kpis').innerHTML = kp;
    $('#resumen').textContent = macro.resumen;
    $('#fecha').textContent = 'Macro: ' + macro.actualizado + ' · IBEX: ' + ibex.fechaDatos;

    // España vs eurozona
    var h = '';
    macro.comparativa.forEach(function (c) {
      var mx = Math.max(c.valorEspana, c.valorZonaEuro) * 1.15;
      var mejor = c.mejorSiMayor ? c.valorEspana >= c.valorZonaEuro : c.valorEspana <= c.valorZonaEuro;
      h += '<div style="margin-bottom:14px"><div style="font-size:13px;margin-bottom:4px">' + esc(c.title) + ' <small style="color:var(--mut)">· ' + esc(c.periodo) + '</small></div>' +
        '<div class="cmp"><small>España</small><div class="bar"><i style="width:' + (c.valorEspana / mx * 100) + '%;background:' + (mejor ? COL.ok : COL.bad) + '"></i></div><b>' + n(c.valorEspana, 1) + ' %</b></div>' +
        '<div class="cmp"><small>Eurozona</small><div class="bar"><i style="width:' + (c.valorZonaEuro / mx * 100) + '%;background:' + COL.mut + '"></i></div><b>' + n(c.valorZonaEuro, 1) + ' %</b></div></div>';
    });
    $('#vsEuro').innerHTML = h;

    // Evolución
    chartBase();
    var SERIES = { ipc: ['Inflación IPC (%)', COL.bad], paro: ['Paro EPA (%)', COL.blue], euribor: ['Euríbor 12m (%)', COL.acc], primaRiesgo: ['Prima de riesgo (pb)', COL.ok], pib: ['PIB interanual (%)', COL.ok], tiposBCE: ['Tipo BCE (%)', COL.mut] };
    var chart, labels = macro.historico.map(function (x) { return x.month; });
    function draw(k) {
      if (chart) chart.destroy();
      chart = lineChart($('#evo'), labels, [{ label: SERIES[k][0], data: macro.historico.map(function (x) { return x[k]; }), color: SERIES[k][1] }]);
    }
    var tb = $('#evoTabs'); tb.innerHTML = '';
    Object.keys(SERIES).forEach(function (k, i) {
      var b = document.createElement('button'); b.type = 'button'; b.textContent = SERIES[k][0].replace(/ \(.*\)/, '');
      b.setAttribute('aria-pressed', i === 0 ? 'true' : 'false');
      b.onclick = function () { tb.querySelectorAll('button').forEach(function (x) { x.setAttribute('aria-pressed', 'false'); }); b.setAttribute('aria-pressed', 'true'); draw(k); };
      tb.appendChild(b);
    });
    draw('ipc');

    // IBEX: mayores movimientos
    var e = ibex.empresas.slice().sort(function (a, b) { return b.d1 - a.d1; });
    function filas(l) { return l.map(function (x) { return '<tr><td><a href="/brujula/fichas/empresa/' + x.slug + '/">' + esc(x.nombre) + '</a></td><td>' + n(x.precio) + '</td><td class="' + cls(x.d1) + '">' + sg(x.d1) + ' %</td></tr>'; }).join(''); }
    $('#movers').innerHTML = '<tbody>' + filas(e.slice(0, 5)) + '<tr><td colspan="3" style="color:var(--mut);font-size:11px;text-align:center">· · ·</td></tr>' + filas(e.slice(-5).reverse()) + '</tbody>';

    // Sectores
    var sec = {};
    ibex.empresas.forEach(function (x) { (sec[x.sector] = sec[x.sector] || []).push(x.d1); });
    var rows = Object.keys(sec).map(function (s) { var a = sec[s]; return [s, a.reduce(function (p, c) { return p + c; }, 0) / a.length, a.length]; }).sort(function (a, b) { return b[1] - a[1]; });
    $('#sectores').innerHTML = rows.map(function (r) { return '<div class="cmp" style="grid-template-columns:130px 1fr 70px"><small>' + esc(r[0]) + ' (' + r[2] + ')</small><div class="bar"><i style="width:' + Math.min(100, Math.abs(r[1]) * 25) + '%;background:' + (r[1] >= 0 ? COL.ok : COL.bad) + '"></i></div><b class="' + cls(r[1]) + '">' + sg(r[1]) + ' %</b></div>'; }).join('');
  }

  /* ---------- Macro ---------- */
  function macroPage(macro) {
    $('#fecha').textContent = 'Actualizado: ' + macro.actualizado;
    chartBase();
    var map = { ipc: ['ipc', COL.bad], paro: ['paro', COL.blue], euribor: ['euribor', COL.acc], prima: ['primaRiesgo', COL.ok], bce: ['tiposBCE', COL.mut], fed: ['fed', COL.blue], pib: ['pib', COL.ok] };
    var labels = macro.historico.map(function (x) { return x.month; });
    var h = '';
    macro.indicadores.forEach(function (i) {
      h += '<section class="card"><h2><span>' + esc(i.title) + '</span><a class="pill" href="/brujula/fichas/indicador/' + i.slug + '/">Ficha</a></h2><div class="body"><div style="display:flex;align-items:baseline;gap:12px;flex-wrap:wrap"><b style="font:600 28px var(--mono)">' + fmtInd(i) + '</b><span class="' + cls(i.change) + '">' + sg(i.change, i.unit === 'pb' ? 0 : 2) + ' · ' + esc(i.changeLabel) + '</span></div><p style="color:var(--mut);margin:4px 0 8px">' + esc(i.description) + '</p><div class="chart" style="height:180px"><canvas id="c-' + i.id + '"></canvas></div></div></section>';
    });
    $('#cards').innerHTML = h;
    macro.indicadores.forEach(function (i) {
      var m = map[i.id]; if (!m) return;
      lineChart($('#c-' + i.id), labels, [{ label: i.title, data: macro.historico.map(function (x) { return x[m[0]]; }), color: m[1] }]);
    });
  }

  /* ---------- IBEX ---------- */
  function ibexPage(ibex) {
    $('#fecha').textContent = 'Cierre: ' + ibex.fechaDatos;
    var ix = ibex.indice;
    $('#kpis').innerHTML =
      '<div class="kpi"><span>IBEX 35</span><b>' + n(ix.precio, 0) + '</b><small class="' + cls(ix.d1) + '">' + sg(ix.d1) + ' % hoy</small></div>' +
      '<div class="kpi"><span>1 mes</span><b class="' + cls(ix.m1) + '">' + sg(ix.m1) + ' %</b><small>6 meses: ' + sg(ix.m6) + ' %</small></div>' +
      '<div class="kpi"><span>En el año</span><b class="' + cls(ix.ytd) + '">' + sg(ix.ytd, 1) + ' %</b><small>12 meses: ' + sg(ix.a1, 1) + ' %</small></div>' +
      '<div class="kpi"><span>Desde máximos</span><b class="dn">' + n(ix.caida, 1) + ' %</b><small>Distancia al máximo de 52 semanas</small></div>';
    chartBase();
    lineChart($('#idx'), ix.spark.map(function (_, i) { return i + 1; }), [{ label: 'IBEX 35', data: ix.spark, color: COL.acc }], { scales: { x: { display: false } }, elements: { point: { radius: 0 } } });
    var sectores = Array.from(new Set(ibex.empresas.map(function (e) { return e.sector; }))).sort();
    var st = { sec: '', key: 'nombre', dir: 1 };
    var tb = $('#sec'); tb.innerHTML = '';
    ['Todos'].concat(sectores).forEach(function (s, i) {
      var b = document.createElement('button'); b.type = 'button'; b.textContent = s; b.setAttribute('aria-pressed', i === 0 ? 'true' : 'false');
      b.onclick = function () { tb.querySelectorAll('button').forEach(function (x) { x.setAttribute('aria-pressed', 'false'); }); b.setAttribute('aria-pressed', 'true'); st.sec = i === 0 ? '' : s; pintar(); };
      tb.appendChild(b);
    });
    var COLS = [['nombre', 'Empresa'], ['sector', 'Sector'], ['precio', 'Precio €'], ['d1', '1 día'], ['m1', '1 mes'], ['m6', '6 meses'], ['ytd', 'Año'], ['a1', '12 meses'], ['caida', 'Desde máx.'], ['rsi', 'RSI']];
    function pintar() {
      var l = ibex.empresas.filter(function (e) { return !st.sec || e.sector === st.sec; });
      l.sort(function (a, b) { var x = a[st.key], y = b[st.key]; return (typeof x === 'string' ? x.localeCompare(y, 'es') : x - y) * st.dir; });
      $('#th').innerHTML = '<tr>' + COLS.map(function (c) { return '<th tabindex="0" data-k="' + c[0] + '" aria-sort="' + (st.key === c[0] ? (st.dir > 0 ? 'ascending' : 'descending') : 'none') + '">' + c[1] + '</th>'; }).join('') + '<th>Tendencia</th></tr>';
      $('#tb').innerHTML = l.map(function (e) {
        return '<tr><td><a href="/brujula/fichas/empresa/' + e.slug + '/">' + esc(e.nombre) + '</a></td><td>' + esc(e.sector) + '</td><td>' + n(e.precio) + '</td>' +
          ['d1', 'm1', 'm6', 'ytd', 'a1'].map(function (k) { return '<td class="' + cls(e[k]) + '">' + sg(e[k]) + ' %</td>'; }).join('') +
          '<td class="dn">' + n(e.caida, 1) + ' %</td><td>' + n(e.rsi, 0) + '</td><td>' + spark(e.spark, 80, 22, e.spark[e.spark.length - 1] >= e.spark[0] ? COL.ok : COL.bad) + '</td></tr>';
      }).join('');
      $('#th').querySelectorAll('th[data-k]').forEach(function (th) {
        function ord() { var k = th.getAttribute('data-k'); st.dir = st.key === k ? -st.dir : (k === 'nombre' || k === 'sector' ? 1 : -1); st.key = k; pintar(); }
        th.onclick = ord; th.onkeydown = function (ev) { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); ord(); } };
      });
    }
    pintar();
  }

  /* ---------- Bancos ---------- */
  function bancosPage(macro, ibex) {
    $('#fecha').textContent = 'Cierre bolsa: ' + ibex.fechaDatos + ' · Tipos: ' + macro.actualizado;
    var b = ibex.empresas.filter(function (e) { return e.sector === 'Banca'; }).sort(function (x, y) { return y.ytd - x.ytd; });
    var ind = {}; macro.indicadores.forEach(function (i) { ind[i.id] = i; });
    $('#kpis').innerHTML =
      '<div class="kpi"><span>Tipo BCE</span><b>' + fmtInd(ind.bce) + '</b><small>' + esc(ind.bce.changeLabel) + '</small></div>' +
      '<div class="kpi"><span>Euríbor 12 meses</span><b>' + fmtInd(ind.euribor) + '</b><small>' + esc(ind.euribor.description) + '</small></div>' +
      '<div class="kpi"><span>Prima de riesgo</span><b>' + fmtInd(ind.prima) + '</b><small>Diferencial con Alemania</small></div>' +
      '<div class="kpi"><span>Bancos en el IBEX</span><b>' + b.length + '</b><small>' + b.map(function (x) { return esc(x.nombre.replace('Banco ', '')); }).join(', ') + '</small></div>';
    chartBase();
    new Chart($('#cmp'), {
      type: 'bar',
      data: { labels: b.map(function (x) { return x.nombre; }), datasets: [{ label: 'En el año (%)', data: b.map(function (x) { return x.ytd; }), backgroundColor: COL.acc }, { label: '12 meses (%)', data: b.map(function (x) { return x.a1; }), backgroundColor: COL.blue }] },
      options: { maintainAspectRatio: false, plugins: { legend: { display: true } } }
    });
    $('#tb').innerHTML = b.map(function (e) {
      return '<tr><td><a href="/brujula/fichas/empresa/' + e.slug + '/">' + esc(e.nombre) + '</a></td><td>' + n(e.precio) + '</td>' +
        ['d1', 'm1', 'm6', 'ytd', 'a1'].map(function (k) { return '<td class="' + cls(e[k]) + '">' + sg(e[k]) + ' %</td>'; }).join('') +
        '<td class="dn">' + n(e.caida, 1) + ' %</td><td>' + spark(e.spark, 80, 22, e.spark[e.spark.length - 1] >= e.spark[0] ? COL.ok : COL.bad) + '</td></tr>';
    }).join('');
  }

  var page = document.body.getAttribute('data-page');
  var need = { panel: ['macro', 'ibex'], macro: ['macro'], ibex: ['ibex'], bancos: ['macro', 'ibex'] }[page] || [];
  Promise.all(need.map(function (k) { return get('/brujula/data/' + k + '.json'); })).then(function (d) {
    if (page === 'panel') panel(d[0], d[1]);
    else if (page === 'macro') macroPage(d[0]);
    else if (page === 'ibex') ibexPage(d[0]);
    else if (page === 'bancos') bancosPage(d[0], d[1]);
  }).catch(function (e) {
    var m = $('#err'); if (m) { m.hidden = false; m.textContent = 'No se pudieron cargar los datos: ' + e.message; }
  });
})();
