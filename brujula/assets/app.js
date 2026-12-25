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
    // El oro va aparte: si falla su archivo, el resto del panel se pinta igual
    get('/brujula/data/oro.json').then(function (o) {
      $('#kpis').insertAdjacentHTML('beforeend', '<a class="kpi" href="/brujula/oro/"><span>Oro</span><b>' + n(o.eur.gramo) + ' €/g</b><small class="' + cls(o.eur.d1) + '">' + sg(o.eur.d1) + ' % en la sesión · ' + sg(o.eur.ytd, 1) + ' % en el año</small></a>');
      $('#fecha').textContent += ' · Oro: ' + o.fecha;
    }).catch(function () {});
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

  /* ---------- Grandes empresas ---------- */
  var PROP = { cotizada: 'Cotizada', familiar: 'Familiar', publica: 'Pública', filial_extranjera: 'Filial extranjera', cooperativa: 'Cooperativa', mutua: 'Mutua', otra: 'Otra' };
  var TIPO = { cifra_negocios: 'Cifra de negocios', ingresos: 'Ingresos', margen_bruto: 'Margen bruto', primas: 'Primas' };
  var PAL = ['#f5b942', '#60a5fa', '#34d399', '#f87171', '#a78bfa', '#fb923c', '#22d3ee', '#f472b6', '#a3e635', '#94a3b8', '#e879f9', '#facc15'];
  function empresasPage(d) {
    $('#fecha').textContent = 'Ranking de ' + d.n_ranking + ' empresas · generado ' + d.generado.slice(0, 10);
    $('#kpis').innerHTML =
      '<div class="kpi"><span>Empresas en el ranking</span><b>' + d.n_ranking + '</b><small>de ' + d.n_candidatas + ' candidatas revisadas</small></div>' +
      '<div class="kpi"><span>Facturación conjunta</span><b>' + n(d.total_facturacion_meur / 1000, 0) + ' mil M€</b><small>Suma de las cifras de cada ejercicio</small></div>' +
      '<div class="kpi"><span>Peso de las 10 primeras</span><b>' + n(d.top10_pct, 1) + ' %</b><small>Sobre la facturación del ranking</small></div>' +
      '<div class="kpi"><span>Empleados</span><b>' + n(d.total_empleados, 0) + '</b><small>Plantilla de las empresas con dato</small></div>';
    chartBase();
    var e = d.empresas;
    var t15 = e.slice(0, 15);
    new Chart($('#top15'), { type: 'bar', data: { labels: t15.map(function (x) { return x.nombre; }), datasets: [{ label: 'Facturación (M€)', data: t15.map(function (x) { return x.facturacion_meur; }), backgroundColor: COL.acc }] },
      options: { indexAxis: 'y', maintainAspectRatio: false, plugins: { legend: { display: false } } } });
    var rep, vistas = { por_sector: 'Sector', por_propiedad: 'Propiedad', por_ccaa: 'Sede' };
    function dibuja(k) {
      if (rep) rep.destroy();
      var ks = Object.keys(d[k]);
      rep = new Chart($('#reparto'), { type: 'doughnut', data: { labels: ks.map(function (s) { return k === 'por_propiedad' ? (PROP[s] || s) : s; }), datasets: [{ data: ks.map(function (s) { return Math.round(d[k][s].facturacion_meur); }), backgroundColor: ks.map(function (_, i) { return PAL[i % PAL.length]; }), borderColor: '#0d1322' }] },
        options: { maintainAspectRatio: false, plugins: { legend: { position: 'right', labels: { boxWidth: 12 } } } } });
    }
    var vt = $('#vista'); vt.innerHTML = '';
    Object.keys(vistas).forEach(function (k, i) {
      var b = document.createElement('button'); b.type = 'button'; b.textContent = vistas[k]; b.setAttribute('aria-pressed', i === 0 ? 'true' : 'false');
      b.onclick = function () { vt.querySelectorAll('button').forEach(function (x) { x.setAttribute('aria-pressed', 'false'); }); b.setAttribute('aria-pressed', 'true'); dibuja(k); };
      vt.appendChild(b);
    });
    dibuja('por_sector');

    var props = Array.from(new Set(e.map(function (x) { return x.propiedad; }))).sort();
    var st = { p: '', key: 'rank', dir: 1 };
    var pt = $('#prop'); pt.innerHTML = '';
    ['Todas'].concat(props).forEach(function (p, i) {
      var b = document.createElement('button'); b.type = 'button'; b.textContent = i === 0 ? p : (PROP[p] || p); b.setAttribute('aria-pressed', i === 0 ? 'true' : 'false');
      b.onclick = function () { pt.querySelectorAll('button').forEach(function (x) { x.setAttribute('aria-pressed', 'false'); }); b.setAttribute('aria-pressed', 'true'); st.p = i === 0 ? '' : p; pintar(); };
      pt.appendChild(b);
    });
    var COLS = [['rank', '#'], ['nombre', 'Empresa'], ['sector_grupo', 'Sector'], ['propiedad', 'Propiedad'], ['facturacion_meur', 'Facturación M€'], ['variacion_pct', 'Var. %'], ['resultado_neto_meur', 'Resultado M€'], ['empleados', 'Empleados'], ['pct_espana', '% España'], ['ejercicio', 'Ejercicio']];
    function num(v, dd) { return v === null || v === undefined ? '–' : n(v, dd); }
    function pintar() {
      var l = e.filter(function (x) { return !st.p || x.propiedad === st.p; });
      l.sort(function (a, b) {
        var x = a[st.key], y = b[st.key];
        if (x === null || x === undefined) return 1; if (y === null || y === undefined) return -1;
        return (typeof x === 'string' ? x.localeCompare(y, 'es') : x - y) * st.dir;
      });
      $('#th').innerHTML = '<tr>' + COLS.map(function (c) { return '<th tabindex="0" data-k="' + c[0] + '" aria-sort="' + (st.key === c[0] ? (st.dir > 0 ? 'ascending' : 'descending') : 'none') + '">' + c[1] + '</th>'; }).join('') + '<th>Tipo de cifra</th></tr>';
      $('#tb').innerHTML = l.map(function (x) {
        return '<tr><td>' + x.rank + '</td><td><a href="/brujula/fichas/gran-empresa/' + x.slug + '/">' + esc(x.nombre) + '</a></td><td title="' + esc(x.actividad || '') + '">' + esc(x.sector_grupo) + '</td><td>' + esc(PROP[x.propiedad] || x.propiedad) + '</td>' +
          '<td>' + num(x.facturacion_meur, 0) + '</td><td class="' + cls(x.variacion_pct) + '">' + (x.variacion_pct === null ? '–' : sg(x.variacion_pct, 1) + ' %') + '</td>' +
          '<td>' + num(x.resultado_neto_meur, 0) + '</td><td>' + num(x.empleados, 0) + '</td><td>' + (x.pct_espana === null || x.pct_espana === undefined ? '–' : n(x.pct_espana, 0) + ' %') + '</td>' +
          '<td>' + esc(x.ejercicio || '–') + '</td><td>' + esc(TIPO[x.tipo_cifra] || x.tipo_cifra || '–') + (x.base_documental === 'nota_prensa' ? ' <span class="pill" title="La cifra procede de la nota de resultados de la empresa, no de las cuentas anuales">nota de resultados</span>' : '') + '</td></tr>';
      }).join('');
      $('#th').querySelectorAll('th[data-k]').forEach(function (th) {
        function ord() { var k = th.getAttribute('data-k'); st.dir = st.key === k ? -st.dir : (k === 'rank' || k === 'nombre' || k === 'sector_grupo' || k === 'propiedad' ? 1 : -1); st.key = k; pintar(); }
        th.onclick = ord; th.onkeydown = function (ev) { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); ord(); } };
      });
    }
    pintar();
    contrasteExterno(d.contraste_externo || []);
    $('#nota').innerHTML = esc(d.criterio) + ' Cada cifra enlaza, en su <a href="/brujula/fichas/">ficha</a>, con el documento original. Información divulgativa; no es asesoramiento financiero. Ver <a href="/brujula/fichas/metodologia/">metodología</a>.';
  }

  /* Contraste con rankings de prensa: solo nombres y puestos, nunca cifras */
  function contrasteExterno(lista) {
    var box = $('#contraste');
    if (!box || !lista.length) return;
    var EST = { en_ranking: ['ok', 'En el ranking'], excluida: ['warn', 'Excluida'], fuera_del_top: ['warn', 'Fuera del top'], no_candidata: ['bad', 'Falta'] };
    box.hidden = false;
    box.querySelector('.body').innerHTML = lista.map(function (r) {
      return '<p class="note" style="margin-top:0">Ranking de <a href="' + esc(r.url) + '" rel="nofollow noopener" target="_blank">' + esc(r.medio) + '</a> (' + esc(r.fecha) + '). ' + esc(r.base) +
        ' Coinciden <b>' + r.n_coinciden + ' de ' + r.n_menciones + '</b> empresas citadas.</p>' +
        '<div class="scroll"><table class="t"><thead><tr><th>Lista en el medio</th><th>Empresa</th><th>Puesto en Brújula</th><th>Estado</th></tr></thead><tbody>' +
        r.menciones.map(function (m) {
          var e = EST[m.estado] || ['', m.estado];
          var nom = m.estado === 'en_ranking' ? '<a href="/brujula/fichas/gran-empresa/' + esc(m.slug) + '/">' + esc(m.nombre) + '</a>' : esc(m.nombre);
          return '<tr><td>' + esc(m.lista) + (m.puesto ? ' · ' + m.puesto + 'ª' : '') + '</td><td>' + nom + '</td><td>' + (m.rank_brujula || '–') +
            '</td><td><span class="pill ' + e[0] + '" title="' + esc(m.detalle) + '">' + e[1] + '</span></td></tr>';
        }).join('') + '</tbody></table></div>' +
        '<p class="note">' + esc(r.diferencia_metodo) + ' ' + esc(r.nota) + '</p>';
    }).join('');
  }

  /* ---------- Patrimonios ---------- */
  function patrimoniosPage(d) {
    var r = d.ranking;
    $('#fecha').textContent = 'Precios de cierre: ' + d.fecha_precios + ' · ' + r.length + ' personas y familias';
    $('#kpis').innerHTML =
      '<div class="kpi"><span>Personas y familias</span><b>' + r.length + '</b><small>de ' + d.n_sociedades_revisadas + ' cotizadas revisadas</small></div>' +
      '<div class="kpi"><span>Patrimonio bursátil conjunto</span><b>' + n(d.total_meur / 1000, 1) + ' mil M€</b><small>Mínimo verificable, no fortuna total</small></div>' +
      '<div class="kpi"><span>Mayor patrimonio bursátil</span><b>' + n(r[0].total_meur / 1000, 1) + ' mil M€</b><small>' + esc(r[0].nombre) + '</small></div>' +
      '<div class="kpi"><span>Peso de las 10 primeras</span><b>' + n(r.slice(0, 10).reduce(function (a, x) { return a + x.total_meur; }, 0) / d.total_meur * 100, 1) + ' %</b><small>Sobre el total del ranking</small></div>';
    chartBase();
    var t = r.slice(0, 15);
    new Chart($('#top15'), { type: 'bar', data: { labels: t.map(function (x) { return x.nombre; }), datasets: [{ label: 'M€', data: t.map(function (x) { return x.total_meur; }), backgroundColor: COL.acc }] },
      options: { indexAxis: 'y', maintainAspectRatio: false, plugins: { legend: { display: false } } } });
    var por = {};
    r.forEach(function (x) { x.participaciones.forEach(function (p) { por[p.empresa] = (por[p.empresa] || 0) + p.valor_meur; }); });
    var ks = Object.keys(por).sort(function (a, b) { return por[b] - por[a]; });
    var top = ks.slice(0, 11), resto = ks.slice(11).reduce(function (a, k) { return a + por[k]; }, 0);
    new Chart($('#reparto'), { type: 'doughnut', data: { labels: top.concat(resto ? ['Otras'] : []), datasets: [{ data: top.map(function (k) { return Math.round(por[k]); }).concat(resto ? [Math.round(resto)] : []), backgroundColor: PAL.concat(['#475569']), borderColor: '#0d1322' }] },
      options: { maintainAspectRatio: false, plugins: { legend: { position: 'right', labels: { boxWidth: 12 } } } } });
    var st = { key: 'rank', dir: 1 };
    var COLS = [['rank', '#'], ['nombre', 'Persona / familia'], ['tipo', 'Tipo'], ['principal', 'Principal participación'], ['pct', '% voto'], ['n_sociedades', 'Cotizadas'], ['total_meur', 'Patrimonio bursátil M€']];
    r.forEach(function (x) { x.principal = x.participaciones[0].empresa; x.pct = x.participaciones[0].pct; });
    function pintar() {
      var l = r.slice().sort(function (a, b) { var x = a[st.key], y = b[st.key]; return (typeof x === 'string' ? x.localeCompare(y, 'es') : x - y) * st.dir; });
      $('#th').innerHTML = '<tr>' + COLS.map(function (c) { return '<th tabindex="0" data-k="' + c[0] + '" aria-sort="' + (st.key === c[0] ? (st.dir > 0 ? 'ascending' : 'descending') : 'none') + '">' + c[1] + '</th>'; }).join('') + '</tr>';
      $('#tb').innerHTML = l.map(function (x) {
        return '<tr><td>' + x.rank + '</td><td><a href="/brujula/fichas/persona/' + x.slug + '/">' + esc(x.nombre) + '</a></td><td>' + esc(x.tipo === 'familia' ? 'Familia' : 'Persona') + '</td><td>' + esc(x.principal) + '</td><td>' + n(x.pct, 2) + ' %</td><td>' + x.n_sociedades + '</td><td>' + n(x.total_meur, 0) + '</td></tr>';
      }).join('');
      $('#th').querySelectorAll('th[data-k]').forEach(function (th) {
        function ord() { var k = th.getAttribute('data-k'); st.dir = st.key === k ? -st.dir : (k === 'rank' || k === 'nombre' || k === 'tipo' || k === 'principal' ? 1 : -1); st.key = k; pintar(); }
        th.onclick = ord; th.onkeydown = function (ev) { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); ord(); } };
      });
    }
    pintar();
    $('#nc').innerHTML = (d.no_cotizadas || []).map(function (e) {
      var tit = (e.titulares || []).map(function (t) { return esc(t.nombre); }).join('; ') || '–';
      var pct = (e.titulares || []).map(function (t) { return t.pct_total === null || t.pct_total === undefined ? '–' : n(t.pct_total, 1) + ' %'; }).join('; ') || '–';
      var pn = e.valor_contable && e.valor_contable.patrimonio_neto_meur !== null && e.valor_contable.patrimonio_neto_meur !== undefined ? n(e.valor_contable.patrimonio_neto_meur, 0) + ' (' + esc(e.valor_contable.ejercicio || '') + ')' : '–';
      return '<tr><td>' + (e.ficha_empresa ? '<a href="' + e.ficha_empresa + '">' + esc(e.empresa) + '</a>' : esc(e.empresa)) + '</td><td>' + tit + '</td><td>' + pct + '</td><td>' + (e.facturacion_meur ? n(e.facturacion_meur, 0) : '–') + '</td><td>' + pn + '</td></tr>';
    }).join('');
    $('#nota').innerHTML = esc(d.criterio) + ' Cada participación enlaza, en la <a href="/brujula/fichas/">ficha</a>, con su documento. Información divulgativa con datos públicos; no es asesoramiento financiero. Ver <a href="/brujula/fichas/metodologia/">metodología</a>.';
  }

  var page = document.body.getAttribute('data-page');
  var need = { patrimonios: ['patrimonios'], panel: ['macro', 'ibex'], macro: ['macro'], ibex: ['ibex'], bancos: ['macro', 'ibex'], empresas: ['empresas'] }[page] || [];
  Promise.all(need.map(function (k) { return get('/brujula/data/' + k + '.json'); })).then(function (d) {
    if (page === 'panel') panel(d[0], d[1]);
    else if (page === 'macro') macroPage(d[0]);
    else if (page === 'ibex') ibexPage(d[0]);
    else if (page === 'bancos') bancosPage(d[0], d[1]);
    else if (page === 'empresas') empresasPage(d[0]);
    else if (page === 'patrimonios') patrimoniosPage(d[0]);
  }).catch(function (e) {
    var m = $('#err'); if (m) { m.hidden = false; m.textContent = 'No se pudieron cargar los datos: ' + e.message; }
  });
})();
