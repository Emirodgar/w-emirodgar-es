/* Observatorio del Gasto Público · renderiza gasto-publico-espana/data.json con ECharts */
(function () {
  'use strict';

  var D = null, GOB = null;
  var charts = {};
  var state = { unidad: 'nominal', unidadEvo: 'real', unidadUe: 'pib', anioTree: null, anioSankey: null };

  // ------------------------------------------------------------------ utilidades
  var $ = function (id) { return document.getElementById(id); };
  var css = function (v) { return getComputedStyle($('gp')).getPropertyValue(v).trim(); };
  var nf = function (dec) { return new Intl.NumberFormat('es-ES', { minimumFractionDigits: dec || 0, maximumFractionDigits: dec || 0 }); };
  var num = function (v, dec) { return v == null || isNaN(v) ? '—' : nf(dec).format(v); };
  var esc = function (s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };

  function mio(v) { // millones de euros a texto
    if (v == null) return '—';
    var a = Math.abs(v);
    if (a >= 1e6) return num(v / 1e6, 2) + ' billones €';
    if (a >= 1e4) return num(v / 1e3, 1) + ' mil M€';
    if (a >= 1e3) return num(v / 1e3, 2) + ' mil M€';
    return num(v, 0) + ' M€';
  }

  var GRUPOS = ['GF10', 'GF07', 'GF09', 'GF04', 'GF01', 'GF03', 'GF02', 'OTRAS'];
  var OTRAS = ['GF05', 'GF06', 'GF08'];
  function colorGrupo(g) {
    var i = GRUPOS.indexOf(g);
    if (OTRAS.indexOf(g) >= 0 || g === 'OTRAS' || i < 0) return css('--other');
    return css('--s' + (i + 1));
  }
  function tinta(hex) { // texto blanco u oscuro según la luminancia del fondo
    var m = /^#?([0-9a-f]{6})$/i.exec(hex); if (!m) return '#fff';
    var n = parseInt(m[1], 16), r = (n >> 16) / 255, gg = (n >> 8 & 255) / 255, b = (n & 255) / 255;
    var L = function (c) { return c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4); };
    var lum = 0.2126 * L(r) + 0.7152 * L(gg) + 0.0722 * L(b);
    return (1.05) / (lum + 0.05) >= 3.5 ? '#fff' : '#1b1d22';
  }
  function grupoDe(f) { return OTRAS.indexOf(f) >= 0 ? 'OTRAS' : f; }
  function nombreFun(f) { return f === 'OTRAS' ? 'Medio ambiente, vivienda y cultura' : D.nombres.funciones[f]; }

  // ------------------------------------------------------------------ conversiones
  var M = {};
  function prepara() {
    M.anios = Object.keys(D.cofog.S13.TOTAL).map(Number).sort();
    M.ult = M.anios[M.anios.length - 1];
    var df = D.macro.deflactor_2015;
    M.anioBase = Math.max.apply(null, Object.keys(df).map(Number));
    M.defBase = df[M.anioBase];
    M.ultDeuda = Math.max.apply(null, Object.keys(D.deuda.deuda_pib).map(Number));
  }
  function conv(v, anio, unidad) {
    if (v == null) return null;
    var a = String(anio);
    var real = v * M.defBase / D.macro.deflactor_2015[a];
    switch (unidad) {
      case 'nominal': return v;
      case 'real': return real;
      case 'hab': return real * 1e6 / (D.macro.poblacion_miles[a] * 1e3);
      case 'habn': return v * 1e6 / (D.macro.poblacion_miles[a] * 1e3);
      case 'pib': return v / D.macro.pib_mio[a] * 100;
    }
  }
  function fmtU(v, unidad) {
    if (v == null) return '—';
    if (unidad === 'hab' || unidad === 'habn') return num(v, 0) + ' €/hab.';
    if (unidad === 'pib') return num(v, 1) + ' % PIB';
    return mio(v);
  }
  function nombreU(unidad) {
    return { real: 'millones de € de ' + M.anioBase, nominal: 'millones de € corrientes', hab: '€ de ' + M.anioBase + ' por habitante', habn: '€ por habitante', pib: '% del PIB' }[unidad];
  }
  function g(sector, cod, anio) { var s = D.cofog[sector][cod]; return s ? s[String(anio)] : null; }
  function gGrupo(sector, grupo, anio) {
    if (grupo !== 'OTRAS') return g(sector, grupo, anio);
    return OTRAS.reduce(function (t, f) { return t + (g(sector, f, anio) || 0); }, 0);
  }

  // ------------------------------------------------------------------ ECharts base
  function base() {
    return {
      textStyle: { fontFamily: 'Inter, system-ui, sans-serif', color: css('--ink-2') },
      animationDuration: 500,
      tooltip: {
        backgroundColor: css('--surface'), borderColor: css('--line'), borderWidth: 1,
        textStyle: { color: css('--ink'), fontSize: 12 }, extraCssText: 'box-shadow:0 6px 24px rgba(0,0,0,.12);border-radius:8px;'
      },
      grid: { left: 8, right: 16, top: 20, bottom: 8, containLabel: true }
    };
  }
  function axisX(data, extra) {
    return Object.assign({ type: 'category', data: data, boundaryGap: false,
      axisLine: { lineStyle: { color: css('--line') } }, axisTick: { show: false },
      axisLabel: { color: css('--ink-3'), fontSize: 11 } }, extra || {});
  }
  function axisY(fmt, extra) {
    return Object.assign({ type: 'value', splitLine: { lineStyle: { color: css('--grid') } },
      axisLabel: { color: css('--ink-3'), fontSize: 11, formatter: fmt } }, extra || {});
  }
  function compact(v) {
    var a = Math.abs(v);
    if (a >= 1e6) return num(v / 1e6, 1) + ' bill.';
    if (a >= 1e3) return num(v / 1e3, 0) + ' mil';
    return num(v, 0);
  }
  function compactU(unidad) {
    return function (v) { return unidad === 'pib' ? num(v, 0) + ' %' : unidad === 'hab' ? num(v, 0) + ' €' : compact(v); };
  }
  function chart(id) {
    var el = $(id);
    if (!el || !window.echarts) return null;
    if (charts[id]) charts[id].dispose();
    charts[id] = echarts.init(el, null, { renderer: 'svg' });
    return charts[id];
  }
  // Bandas de presidentes del Gobierno (referencia temporal)
  function bandas(desde, hasta) {
    if (!GOB) return [];
    var out = [];
    GOB.periodos.forEach(function (p, i) {
      var a = Math.max(p.desde, desde), b = Math.min(p.hasta || 9999, hasta);
      if (a >= b && !(a === b && a === hasta)) return;
      var ap = p.presidente.split(' ');
      var corto = ap.length > 2 ? ap.slice(-2).join(' ') : ap[ap.length - 1];
      if (p.presidente.indexOf('Zapatero') >= 0) corto = 'Zapatero';
      if (p.presidente.indexOf('Calvo') >= 0) corto = 'Calvo-Sotelo';
      out.push([{ xAxis: String(a), name: corto, itemStyle: { color: i % 2 ? 'transparent' : css('--band') } }, { xAxis: String(b) }]);
    });
    return out;
  }
  function serieBandas(desde, hasta) {
    return { type: 'line', data: [], silent: true, markArea: { silent: true, label: { color: css('--ink-3'), fontSize: 10, position: 'insideTop' }, data: bandas(desde, hasta) } };
  }

  // ------------------------------------------------------------------ cabecera y KPIs
  function renderCabecera() {
    var u = M.ult, a = String(u);
    var tot = g('S13', 'TOTAL', u);
    var pib = tot / D.macro.pib_mio[a] * 100;
    var hab = tot * 1e6 / (D.macro.poblacion_miles[a] * 1e3);
    var cada = function (c) { return num(g('S13', c, u) / tot * 100, 0); };
    var intCof = g('S13', 'GF0107', u);
    $('lead').innerHTML = 'En <strong>' + u + '</strong> las administraciones públicas españolas gastaron <strong>' + mio(tot) +
      '</strong>, el ' + num(pib, 1) + ' % del PIB: <strong>' + num(hab, 0) + ' € por habitante</strong>. De cada 100 euros, ' +
      cada('GF10') + ' fueron a protección social, ' + cada('GF07') + ' a sanidad, ' + cada('GF09') + ' a educación y ' +
      num(intCof / tot * 100, 0) + ' a pagar intereses de la deuda.';
    var dU = String(M.ultDeuda);
    var kp = [
      { l: 'Gasto público total (' + u + ')', v: mio(tot), n: num(pib, 1) + ' % del PIB' },
      { l: 'Gasto por habitante (' + u + ')', v: num(hab, 0) + '<small>€</small>', n: num(hab / 12, 0) + ' € al mes por persona' },
      { l: 'Pensiones de jubilación (' + u + ')', v: mio(g('S13', 'GF1002', u)), n: num(g('S13', 'GF1002', u) / tot * 100, 1) + ' % de todo el gasto' },
      { l: 'Deuda pública (' + dU + ')', v: num(D.deuda.deuda_pib[dU], 1) + '<small>% PIB</small>', n: mio(D.deuda.deuda_mio[dU]) },
      { l: 'Intereses de la deuda (' + dU + ')', v: mio(D.deuda.intereses_mio[dU]), n: num(D.deuda.intereses_mio[dU] * 1e6 / (D.macro.poblacion_miles[dU] * 1e3), 0) + ' € por habitante' },
      { l: 'Déficit (' + dU + ')', v: num(-D.deuda.deficit_pib[dU], 1) + '<small>% PIB</small>', n: mio(-D.deuda.deficit_mio[dU]) + ' gastados de más' }
    ];
    $('kpis').innerHTML = kp.map(function (k) {
      return '<div class="gp-kpi"><p class="gp-kpi__l">' + k.l + '</p><p class="gp-kpi__v">' + k.v + '</p><p class="gp-kpi__n">' + k.n + '</p></div>';
    }).join('');
    $('updated').textContent = 'Datos actualizados el ' + new Date(D.generado).toLocaleDateString('es-ES', { day: 'numeric', month: 'long', year: 'numeric' }) +
      '. Último año completo por función: ' + u + '; deuda y déficit: ' + dU + '.';
  }

  // ------------------------------------------------------------------ 1. treemap
  function renderTree() {
    var u = state.unidad, y = state.anioTree;
    var datos = Object.keys(D.nombres.funciones).map(function (f) {
      var hijos = Object.keys(D.nombres.subfunciones).filter(function (s) { return s.indexOf(f) === 0 && s !== 'GF0108'; })
        .map(function (s) { var v = conv(g('S13', s, y), y, u); return v > 0 ? { name: D.nombres.subfunciones[s], value: v } : null; })
        .filter(Boolean);
      var col = colorGrupo(grupoDe(f)), tx = tinta(col);
      hijos.forEach(function (h) { h.label = { color: tx }; });
      return { name: D.nombres.funciones[f], value: conv(g('S13', f, y), y, u), children: hijos, itemStyle: { color: col }, label: { color: tx }, upperLabel: { color: tx } };
    }).filter(function (n) { return n.value > 0; });
    var total = conv(g('S13', 'TOTAL', y), y, u);
    var corto = function (v) {
      if (u === 'pib') return num(v, 1) + ' % PIB';
      if (u === 'habn') return num(v, 0) + ' €/hab.';
      return v >= 1000 ? num(v / 1000, 1) + ' mil M€' : num(v, 0) + ' M€';
    };
    var c = chart('chTree'); if (!c) return;
    var o = base();
    o.tooltip.formatter = function (p) {
      var path = p.treePathInfo.slice(1).map(function (x) { return x.name; }).join(' › ');
      return '<b>' + esc(path) + '</b><br>' + fmtU(p.value, u) + ' · ' + num(p.value / total * 100, 1) + ' % del total';
    };
    o.series = [{
      type: 'treemap', name: 'Todo el gasto', data: datos, roam: false, nodeClick: 'zoomToNode', width: '100%', height: '90%', top: 0,
      breadcrumb: { bottom: 0, itemStyle: { color: css('--surface'), borderColor: css('--line'), textStyle: { color: css('--ink') } } },
      leafDepth: 2, visibleMin: 300,
      label: { show: true, color: '#fff', fontSize: 12, overflow: 'truncate',
        formatter: function (p) { return p.name + '\n' + corto(p.value); } },
      upperLabel: { show: true, height: 22, color: '#fff', fontWeight: 600, fontSize: 12,
        formatter: function (p) { return p.treePathInfo.length < 2 ? 'Total: ' + fmtU(p.value, u) : p.name + '  ' + corto(p.value); } },
      levels: [
        { itemStyle: { borderColor: css('--surface'), borderWidth: 0, gapWidth: 4 } },
        { itemStyle: { borderColor: css('--surface'), borderWidth: 0, gapWidth: 2 },
          upperLabel: { show: true } },
        { itemStyle: { borderColor: css('--surface'), borderWidth: 1, gapWidth: 1 } }
      ]
    }];
    c.setOption(o);
    $('anioTreeOut').textContent = y;

    // frase y tabla
    var subs = Object.keys(D.nombres.subfunciones).filter(function (s) { return s !== 'GF0108'; })
      .map(function (s) { return [s, g('S13', s, y) || 0]; }).sort(function (a, b) { return b[1] - a[1]; });
    var tot = g('S13', 'TOTAL', y);
    $('insTree').innerHTML = 'En ' + y + ' las tres mayores partidas fueron <b>' + subs.slice(0, 3).map(function (s) {
      return D.nombres.subfunciones[s[0]].toLowerCase() + '</b> (' + num(s[1] / tot * 100, 1) + ' %)';
    }).join(', <b>').replace(/, <b>([^,]*)$/, ' y <b>$1') + '. Juntas suman ' + num(subs.slice(0, 3).reduce(function (t, s) { return t + s[1]; }, 0) / tot * 100, 0) + ' de cada 100 euros.';
    var filas = '';
    Object.keys(D.nombres.funciones).forEach(function (f) {
      var v = g('S13', f, y);
      filas += '<tr><td><b>' + D.nombres.funciones[f] + '</b></td><td>' + fmtU(conv(v, y, u), u) + '</td><td>' + num(v / tot * 100, 1) + ' %</td></tr>';
      Object.keys(D.nombres.subfunciones).forEach(function (s) {
        if (s.indexOf(f) !== 0 || s === 'GF0108') return;
        var w = g('S13', s, y); if (!w) return;
        filas += '<tr><td style="padding-left:20px">' + D.nombres.subfunciones[s] + '</td><td>' + fmtU(conv(w, y, u), u) + '</td><td>' + num(w / tot * 100, 1) + ' %</td></tr>';
      });
    });
    $('tabTree').innerHTML = '<table class="gp-table"><thead><tr><th>Función (' + y + ')</th><th>' + nombreU(u) + '</th><th>% del total</th></tr></thead><tbody>' + filas + '</tbody></table>';
  }

  // ------------------------------------------------------------------ 2. sankey y administraciones
  var SUBS = ['S1311', 'S1312', 'S1313', 'S1314'];
  function gastoAdm(s, y) { return (g(s, 'TOTAL', y) || 0) - (g(s, 'GF0108', y) || 0); }
  function renderSankey() {
    var y = state.anioSankey;
    var nodes = [], links = [];
    var movil = $('chSankey').clientWidth < 600;
    var CORTO = { S1311: 'Estado', S1312: 'CCAA', S1313: 'Locales', S1314: 'Seg. Social' };
    var nomA = function (s) { return movil ? CORTO[s] : D.nombres.administraciones[s]; };
    SUBS.forEach(function (s) { nodes.push({ name: nomA(s), itemStyle: { color: css('--ink-2') } }); });
    GRUPOS.forEach(function (gr) { nodes.push({ name: nombreFun(gr), itemStyle: { color: colorGrupo(gr) } }); });
    SUBS.forEach(function (s) {
      GRUPOS.forEach(function (gr) {
        var v = gGrupo(s, gr, y) || 0;
        if (gr === 'GF01') v -= (g(s, 'GF0108', y) || 0);
        if (v > 0) links.push({ source: nomA(s), target: nombreFun(gr), value: v });
      });
    });
    var total = links.reduce(function (t, l) { return t + l.value; }, 0);
    var c = chart('chSankey'); if (!c) return;
    var o = base();
    o.tooltip.formatter = function (p) {
      if (p.dataType === 'edge') return esc(p.data.source) + ' → <b>' + esc(p.data.target) + '</b><br>' + mio(p.data.value) + ' (' + num(p.data.value / total * 100, 1) + ' % del total)';
      return '<b>' + esc(p.name) + '</b><br>' + mio(p.value) + ' (' + num(p.value / total * 100, 1) + ' %)';
    };
    o.series = [{
      type: 'sankey', data: nodes, links: links, left: movil ? 78 : 150, right: movil ? 140 : 210, top: 8, bottom: 8, nodeWidth: 14, nodeGap: 12,
      layoutIterations: 0, emphasis: { focus: 'adjacency' },
      lineStyle: { color: 'target', opacity: 0.38, curveness: 0.5 },
      label: { color: css('--ink'), fontSize: movil ? 10 : 12, width: movil ? 136 : 200, overflow: 'truncate', formatter: function (p) { return p.name + '  {v|' + num(p.value / total * 100, 0) + ' %}'; }, rich: { v: { color: css('--ink-3'), fontSize: 11 } } },
      levels: [{ depth: 0, label: movil ? { position: 'left', width: 72, formatter: '{b}' } : { position: 'left' } }]
    }];
    c.setOption(o);
    $('anioSankeyOut').textContent = y;
    var porAdm = SUBS.map(function (s) { return [s, gastoAdm(s, y)]; });
    var cc = porAdm[1][1], ss = porAdm[3][1];
    $('insSankey').innerHTML = 'En ' + y + ' las <b>comunidades autónomas</b> gastaron ' + mio(cc) + ' (' + num(cc / total * 100, 0) + ' % del total), sobre todo en sanidad y educación; la <b>Seguridad Social</b>, ' + mio(ss) + ' (' + num(ss / total * 100, 0) + ' %), casi todo en pensiones.';
  }
  function renderAdminEvo() {
    var c = chart('chAdminEvo'); if (!c) return;
    var o = base();
    var cols = [css('--s1'), css('--s2'), css('--s3'), css('--s7')];
    o.tooltip.trigger = 'axis';
    o.tooltip.valueFormatter = function (v) { return mio(v); };
    o.grid.right = 150;
    o.xAxis = axisX(M.anios.map(String));
    o.yAxis = axisY(compact);
    o.series = SUBS.map(function (s, i) {
      return { name: D.nombres.administraciones[s], type: 'line', showSymbol: false, lineStyle: { width: 2 }, color: cols[i],
        data: M.anios.map(function (y) { return conv(gastoAdm(s, y), y, 'real'); }),
        endLabel: { show: true, formatter: '{a}', color: css('--ink-2'), fontSize: 11 }, labelLayout: { moveOverlap: 'shiftY' } };
    });
    c.setOption(o);
  }
  function renderEcon() {
    var c = chart('chEcon'); if (!c) return;
    var a = String(M.ult), ag = D.agregados.S13;
    var te = ag.TE[a];
    var items = Object.keys(D.nombres.economica).map(function (k) { return [D.nombres.economica[k], ag[k][a]]; });
    var resto = te - items.reduce(function (t, x) { return t + x[1]; }, 0);
    if (resto > 0) items.push(['Otros gastos', resto]);
    items.sort(function (x, y) { return x[1] - y[1]; });
    var o = base();
    o.grid.right = 70;
    o.tooltip.formatter = function (p) { return '<b>' + esc(p.name) + '</b><br>' + mio(p.value) + ' · ' + num(p.value / te * 100, 1) + ' %'; };
    o.xAxis = axisY(compact, { type: 'value' });
    o.yAxis = { type: 'category', data: items.map(function (x) { return x[0]; }), axisTick: { show: false }, axisLine: { show: false },
      axisLabel: { color: css('--ink-2'), fontSize: 11, width: 190, overflow: 'break' } };
    o.series = [{ type: 'bar', data: items.map(function (x) { return x[1]; }), barWidth: '58%', color: css('--s1'),
      itemStyle: { borderRadius: [0, 4, 4, 0] },
      label: { show: true, position: 'right', color: css('--ink-2'), fontSize: 11, formatter: function (p) { return num(p.value / te * 100, 0) + ' %'; } } }];
    c.setOption(o);
  }

  // ------------------------------------------------------------------ 3. evolución
  function renderEvo() {
    var u = state.unidadEvo;
    var c = chart('chEvo'); if (!c) return;
    var o = base();
    var xs = M.anios.map(String);
    o.tooltip.trigger = 'axis';
    o.tooltip.order = 'seriesDesc';
    o.tooltip.valueFormatter = function (v) { return fmtU(v, u); };
    o.legend = { top: 0, left: 0, textStyle: { color: css('--ink-2'), fontSize: 11 }, itemWidth: 10, itemHeight: 10, icon: 'roundRect' };
    o.grid.top = 64;
    o.xAxis = axisX(xs);
    o.yAxis = axisY(compactU(u));
    o.series = GRUPOS.map(function (gr) {
      return { name: nombreFun(gr), type: 'line', stack: 't', showSymbol: false, lineStyle: { width: 0 }, color: colorGrupo(gr),
        areaStyle: { opacity: 0.9 }, emphasis: { focus: 'series' },
        data: M.anios.map(function (y) { return conv(gGrupo('S13', gr, y), y, u); }) };
    });
    o.series.push(serieBandas(M.anios[0], M.ult));
    c.setOption(o);
  }
  function renderCrec() {
    var y1 = M.ult, y0 = y1 - 20;
    $('dCrec').textContent = 'Variación del gasto real (descontada la inflación) entre ' + y0 + ' y ' + y1 + '. En ese tiempo la población creció un ' +
      num((D.macro.poblacion_miles[y1] / D.macro.poblacion_miles[y0] - 1) * 100, 0) + ' %.';
    var filas = Object.keys(D.nombres.funciones).map(function (f) {
      return [D.nombres.funciones[f], (conv(g('S13', f, y1), y1, 'real') / conv(g('S13', f, y0), y0, 'real') - 1) * 100];
    });
    filas.push(['Intereses de la deuda', (conv(g('S13', 'GF0107', y1), y1, 'real') / conv(g('S13', 'GF0107', y0), y0, 'real') - 1) * 100]);
    filas.push(['TOTAL', (conv(g('S13', 'TOTAL', y1), y1, 'real') / conv(g('S13', 'TOTAL', y0), y0, 'real') - 1) * 100]);
    filas.sort(function (a, b) { return a[1] - b[1]; });
    var c = chart('chCrec'); if (!c) return;
    var o = base();
    o.grid.right = 50;
    o.tooltip.formatter = function (p) { return '<b>' + esc(p.name) + '</b><br>' + (p.value > 0 ? '+' : '') + num(p.value, 0) + ' % en términos reales'; };
    o.xAxis = axisY(function (v) { return v + ' %'; });
    o.yAxis = { type: 'category', data: filas.map(function (f) { return f[0]; }), axisTick: { show: false }, axisLine: { lineStyle: { color: css('--line') } },
      axisLabel: { color: css('--ink-2'), fontSize: 11, formatter: function (v) { return v === 'TOTAL' ? '{b|Total}' : v; }, rich: { b: { fontWeight: 700, color: css('--ink') } } } };
    o.series = [{ type: 'bar', barWidth: '58%',
      data: filas.map(function (f) { return { value: f[1], itemStyle: { color: f[1] >= 0 ? css('--pos') : css('--neg'), borderRadius: f[1] >= 0 ? [0, 4, 4, 0] : [4, 0, 0, 4], opacity: f[0] === 'TOTAL' ? 1 : 0.85 } }; }),
      label: { show: true, position: 'right', color: css('--ink-2'), fontSize: 11, formatter: function (p) { return (p.value > 0 ? '+' : '') + num(p.value, 0) + ' %'; } } }];
    c.setOption(o);
  }
  function renderIngGas() {
    var c = chart('chIngGas'); if (!c) return;
    var ag = D.agregados.S13;
    var xs = M.anios.map(String);
    var o = base();
    o.tooltip.trigger = 'axis';
    o.tooltip.formatter = function (ps) {
      var y = ps[0].axisValue, gg = conv(ag.TE[y], y, 'real'), ii = conv(ag.TR[y], y, 'real');
      return '<b>' + y + '</b><br>Gastos: ' + mio(gg) + '<br>Ingresos: ' + mio(ii) + '<br>' + (ii >= gg ? 'Superávit: ' : 'Déficit: ') + mio(Math.abs(ii - gg)) + ' (' + num(Math.abs(D.agregados.S13.B9[y]) / D.macro.pib_mio[y] * 100, 1) + ' % PIB)';
    };
    o.grid.right = 70;
    o.xAxis = axisX(xs);
    o.yAxis = axisY(compact, { min: function (v) { return Math.floor(v.min / 1e5) * 1e5; } });
    o.series = [
      { name: 'Gastos', type: 'line', showSymbol: false, color: css('--s2'), lineStyle: { width: 2 }, data: M.anios.map(function (y) { return conv(ag.TE[y], y, 'real'); }), endLabel: { show: true, formatter: '{a}', color: css('--ink-2'), fontSize: 11 }, labelLayout: { moveOverlap: 'shiftY' } },
      { name: 'Ingresos', type: 'line', showSymbol: false, color: css('--s1'), lineStyle: { width: 2 }, data: M.anios.map(function (y) { return conv(ag.TR[y], y, 'real'); }), endLabel: { show: true, formatter: '{a}', color: css('--ink-2'), fontSize: 11 }, labelLayout: { moveOverlap: 'shiftY' } },
      serieBandas(M.anios[0], M.ult)
    ];
    c.setOption(o);
  }

  // ------------------------------------------------------------------ 4. por habitante y Europa
  function renderHab() {
    var y = M.ult;
    $('hHabFun').textContent = 'Gasto por habitante en ' + y + ': ' + num(conv(g('S13', 'TOTAL', y), y, 'habn'), 0) + ' €';
    var filas = Object.keys(D.nombres.funciones).map(function (f) { return [f, conv(g('S13', f, y), y, 'habn')]; }).sort(function (a, b) { return a[1] - b[1]; });
    var c = chart('chHab'); if (!c) return;
    var o = base();
    o.grid.right = 60;
    o.tooltip.formatter = function (p) { return '<b>' + esc(p.name) + '</b><br>' + num(p.value, 0) + ' € por habitante (' + num(p.value / 12, 0) + ' € al mes)'; };
    o.xAxis = axisY(function (v) { return num(v, 0) + ' €'; });
    o.yAxis = { type: 'category', data: filas.map(function (f) { return D.nombres.funciones[f[0]]; }), axisTick: { show: false }, axisLine: { show: false }, axisLabel: { color: css('--ink-2'), fontSize: 11 } };
    o.series = [{ type: 'bar', barWidth: '58%', data: filas.map(function (f) { return { value: f[1], itemStyle: { color: colorGrupo(grupoDe(f[0])), borderRadius: [0, 4, 4, 0] } }; }),
      label: { show: true, position: 'right', color: css('--ink-2'), fontSize: 11, formatter: function (p) { return num(p.value, 0) + ' €'; } } }];
    c.setOption(o);
  }
  function anioUe() {
    var ys = Object.keys(D.ue.pc_pib.ES.TOTAL).map(Number);
    var y = Math.max.apply(null, ys);
    while (y > 2005 && !D.ue.pc_pib.EU27_2020.TOTAL[y]) y--;
    return String(y);
  }
  function renderUe() {
    var u = state.unidadUe, y = anioUe();
    $('hUe').textContent = 'España en Europa (' + y + ')';
    var filas = Object.keys(D.nombres.paises).map(function (p) {
      var v = u === 'pib' ? D.ue.pc_pib[p].TOTAL[y] : D.ue.per_capita[p][y];
      return [p, v];
    }).filter(function (f) { return f[1] != null; }).sort(function (a, b) { return a[1] - b[1]; });
    var c = chart('chUe'); if (!c) return;
    var o = base();
    o.grid.right = 60;
    var f = function (v) { return u === 'pib' ? num(v, 1) + ' %' : num(v, 0) + ' €'; };
    o.tooltip.formatter = function (p) { return '<b>' + esc(p.name) + '</b><br>' + (u === 'pib' ? f(p.value) + ' del PIB' : f(p.value) + ' por habitante (corrientes)'); };
    o.xAxis = axisY(function (v) { return u === 'pib' ? v + ' %' : compact(v); });
    o.yAxis = { type: 'category', data: filas.map(function (x) { return D.nombres.paises[x[0]]; }), axisTick: { show: false }, axisLine: { show: false },
      axisLabel: { fontSize: 11, color: css('--ink-2'), formatter: function (v) { return v === 'España' ? '{b|España}' : v; }, rich: { b: { fontWeight: 700, color: css('--ink') } } } };
    o.series = [{ type: 'bar', barWidth: '58%',
      data: filas.map(function (x) { var es = x[0] === 'ES', ue = x[0] === 'EU27_2020' || x[0] === 'EA20';
        return { value: x[1], itemStyle: { color: es ? css('--accent') : ue ? css('--ink-2') : css('--other'), borderRadius: [0, 4, 4, 0] } }; }),
      label: { show: true, position: 'right', color: css('--ink-2'), fontSize: 11, formatter: function (p) { return f(p.value); } } }];
    c.setOption(o);
  }
  function renderUeFun() {
    var y = anioUe();
    var fs = Object.keys(D.nombres.funciones);
    var es = fs.map(function (f) { return D.ue.pc_pib.ES[f][y]; }), ue = fs.map(function (f) { return D.ue.pc_pib.EU27_2020[f][y]; });
    var mas = [], menos = [];
    fs.forEach(function (f, i) { var d = es[i] - ue[i]; if (d >= 0.3) mas.push(D.nombres.funciones[f].toLowerCase()); if (d <= -0.3) menos.push(D.nombres.funciones[f].toLowerCase()); });
    $('dUeFun').textContent = '% del PIB en ' + y + '. España gasta menos que la media europea en ' + (menos.join(', ') || '—') + (mas.length ? ', y más en ' + mas.join(', ') : '') + '.';
    var c = chart('chUeFun'); if (!c) return;
    var o = base();
    o.legend = { top: 0, right: 0, textStyle: { color: css('--ink-2'), fontSize: 11 }, itemWidth: 10, itemHeight: 10, icon: 'roundRect' };
    o.grid.top = 32;
    o.tooltip.trigger = 'axis';
    o.tooltip.axisPointer = { type: 'shadow' };
    o.tooltip.valueFormatter = function (v) { return num(v, 1) + ' % PIB'; };
    o.xAxis = { type: 'category', data: fs.map(function (f) { return D.nombres.funciones[f]; }), axisTick: { show: false }, axisLine: { lineStyle: { color: css('--line') } },
      axisLabel: { color: css('--ink-2'), fontSize: 11, interval: 0, width: 92, overflow: 'break' } };
    o.yAxis = axisY(function (v) { return v + ' %'; });
    o.series = [
      { name: 'España', type: 'bar', data: es, color: css('--accent'), barGap: '10%', itemStyle: { borderRadius: [4, 4, 0, 0] } },
      { name: 'UE-27', type: 'bar', data: ue, color: css('--other'), itemStyle: { borderRadius: [4, 4, 0, 0] } }
    ];
    c.setOption(o);
  }

  // ------------------------------------------------------------------ 9. deuda
  function renderDeuda() {
    var dd = D.deuda;
    var ys = Object.keys(dd.deuda_pib).sort();
    var c = chart('chDeuda');
    if (c) {
      var o = base();
      o.tooltip.trigger = 'axis';
      o.tooltip.formatter = function (ps) { var y = ps[0].axisValue; return '<b>' + y + '</b><br>' + num(dd.deuda_pib[y], 1) + ' % del PIB<br>' + mio(dd.deuda_mio[y]); };
      o.xAxis = axisX(ys);
      o.yAxis = axisY(function (v) { return v + ' %'; });
      o.series = [{ type: 'line', showSymbol: false, color: css('--s7'), lineStyle: { width: 2 }, areaStyle: { opacity: 0.12 },
        data: ys.map(function (y) { return dd.deuda_pib[y]; }),
        markLine: { silent: true, symbol: 'none', lineStyle: { color: css('--ink-3'), type: 'solid', width: 1 }, label: { formatter: 'Límite UE 60 %', color: css('--ink-3'), fontSize: 10, position: 'insideStartTop' }, data: [{ yAxis: 60 }] } },
        serieBandas(Number(ys[0]), Number(ys[ys.length - 1]))];
      c.setOption(o);
    }
    var ci = chart('chInt');
    var yi = Object.keys(dd.intereses_mio).sort();
    if (ci) {
      var oi = base();
      oi.tooltip.trigger = 'axis';
      oi.tooltip.axisPointer = { type: 'shadow' };
      oi.tooltip.formatter = function (ps) { var y = ps[0].axisValue; return '<b>' + y + '</b><br>' + mio(dd.intereses_mio[y]) + '<br>' + num(dd.intereses_pib[y], 1) + ' % del PIB'; };
      oi.xAxis = axisX(yi, { boundaryGap: true });
      oi.yAxis = axisY(compact);
      oi.series = [{ type: 'bar', barWidth: '64%', color: css('--s2'), itemStyle: { borderRadius: [4, 4, 0, 0] }, data: yi.map(function (y) { return dd.intereses_mio[y]; }) }];
      ci.setOption(oi);
    }
    // frase: intereses frente a otras políticas
    var y = M.ult, it = g('S13', 'GF0107', y);
    var comp = ['GF02', 'GF03', 'GF05', 'GF08', 'GF06'].filter(function (f) { return g('S13', f, y) < it; }).map(function (f) { return D.nombres.funciones[f].toLowerCase(); });
    var uni = g('S13', 'GF0904', y);
    var dU = String(M.ultDeuda);
    $('insDeuda').innerHTML = 'En ' + dU + ' España pagó <b>' + mio(dd.intereses_mio[dU]) + ' en intereses</b>, unos ' + num(dd.intereses_mio[dU] * 1e6 / (D.macro.poblacion_miles[dU] * 1e3), 0) + ' € por habitante. ' +
      (comp.length ? 'En ' + y + ' los intereses ya superaban lo que se gastó en ' + comp.join(', ') + (uni && uni < it ? ', y también en universidades (' + mio(uni) + ')' : '') + '.' : '');

    var ct = chart('chTen');
    if (ct) {
      var tk = Object.keys(D.nombres.tenedores).filter(function (t) { return Object.keys(dd.tenedores[t] || {}).length; });
      var ty = Object.keys(dd.tenedores.S2).sort().filter(function (y) { return Number(y) >= 2000; });
      var tot = function (y) { return tk.reduce(function (s, t) { return s + (dd.tenedores[t][y] || 0); }, 0); };
      var last = ty[ty.length - 1];
      $('dTen').textContent = 'Porcentaje de la deuda en manos de cada tipo de inversor (Eurostat publica este desglose desde 2020). En ' + last + ', el ' + num(dd.tenedores.S2[last] / tot(last) * 100, 0) +
        ' % estaba en manos extranjeras y el ' + num(dd.tenedores.S121[last] / tot(last) * 100, 0) + ' % en el Banco de España, sobre todo por las compras del BCE.';
      var ot = base();
      var colT = { S121: css('--s5'), S122_S123: css('--s1'), 'S124-S129': css('--s3'), S11_S14_S15: css('--s4'), S13: css('--other'), S2: css('--s2') };
      ot.tooltip.trigger = 'axis';
      ot.tooltip.order = 'seriesDesc';
      ot.tooltip.valueFormatter = function (v) { return num(v, 1) + ' %'; };
      ot.legend = { top: 0, left: 0, textStyle: { color: css('--ink-2'), fontSize: 11 }, itemWidth: 10, itemHeight: 10, icon: 'roundRect' };
      ot.grid.top = 60;
      ot.xAxis = axisX(ty);
      ot.yAxis = axisY(function (v) { return v + ' %'; }, { max: 100 });
      ot.series = tk.map(function (t, i) {
        return { name: D.nombres.tenedores[t], type: 'line', stack: 't', showSymbol: false, lineStyle: { width: 0 }, areaStyle: { opacity: 0.9 }, color: colT[t],
          data: ty.map(function (y) { return (dd.tenedores[t][y] || 0) / tot(y) * 100; }) };
      });
      ct.setOption(ot);
    }
    var ca = chart('chDeudaAdm');
    if (ca) {
      var oa = base();
      var ay = Object.keys(dd.por_admin.S1311).sort();
      var cols2 = [css('--s1'), css('--s2'), css('--s3'), css('--s7')];
      oa.tooltip.trigger = 'axis';
      oa.tooltip.valueFormatter = function (v) { return mio(v); };
      oa.grid.right = 150;
      oa.xAxis = axisX(ay);
      oa.yAxis = axisY(compact);
      oa.series = SUBS.map(function (s, i) {
        return { name: D.nombres.administraciones[s], type: 'line', showSymbol: false, lineStyle: { width: 2 }, color: cols2[i],
          data: ay.map(function (y) { return dd.por_admin[s][y]; }), endLabel: { show: true, formatter: '{a}', color: css('--ink-2'), fontSize: 11 }, labelLayout: { moveOverlap: 'shiftY' } };
      });
      ca.setOption(oa);
    }
  }

  // ------------------------------------------------------------------ fuentes españolas (bloques opcionales)
  function pendiente(id, titulo, texto) {
    $(id).innerHTML = '<div class="gp-pend"><b>' + titulo + '</b><br>' + texto + '</div>';
  }
  function renderEspana() {
    var E = D.espana || {};
    var R = window.GP_ESPANA || {};
    var h = { css: css, num: num, mio: mio, esc: esc, chart: chart, base: base, axisX: axisX, axisY: axisY, compact: compact, M: M, D: D, conv: conv };
    var bloques = [
      ['ministerios', E.estado, 'los Presupuestos Generales del Estado (IGAE)'],
      ['ejecucion', E.estado, 'la ejecución del presupuesto del Estado (IGAE)'],
      ['subvenciones', E.bdns, 'la Base de Datos Nacional de Subvenciones (BDNS)'],
      ['ccaa', E.ccaa, 'el gasto autonómico por función (IGAE) y la deuda por comunidad (Banco de España)']
    ];
    bloques.forEach(function (b) {
      try {
        if (b[1] && R[b[0]]) return R[b[0]](b[1], h);
      } catch (e) { console.error(b[0], e); }
      pendiente(b[0] + 'Body', 'Datos no disponibles', 'Este bloque se alimenta de ' + b[2] + ' y no se ha podido cargar.');
    });
  }

  // ------------------------------------------------------------------ fuentes y FAQ
  function renderFuentes() {
    $('fuentes').innerHTML = D.fuentes.map(function (f) {
      return '<li><a href="' + esc(f.url) + '" rel="noopener" target="_blank">' + esc(f.nombre) + '</a>' + (f.actualizado ? ' <span>· actualizado por la fuente el ' + esc(f.actualizado) + '</span>' : '') + '</li>';
    }).join('');
  }
  function renderFaq() {
    var u = M.ult, a = String(u), tot = g('S13', 'TOTAL', u), dU = String(M.ultDeuda);
    var hab = tot * 1e6 / (D.macro.poblacion_miles[a] * 1e3);
    var top = Object.keys(D.nombres.funciones).sort(function (x, y) { return g('S13', y, u) - g('S13', x, u); });
    var yUe = anioUe();
    var faqs = [
      ['¿Cuánto gasta el sector público en España?', 'En ' + u + ' el conjunto de las administraciones públicas (Estado, comunidades autónomas, corporaciones locales y Seguridad Social) gastó ' + mio(tot) + ', el ' + num(tot / D.macro.pib_mio[a] * 100, 1) + ' % del PIB, según Eurostat.'],
      ['¿En qué se gasta más dinero público?', 'La mayor función es ' + D.nombres.funciones[top[0]].toLowerCase() + ' (' + num(g('S13', top[0], u) / tot * 100, 1) + ' % del gasto), seguida de ' + D.nombres.funciones[top[1]].toLowerCase() + ' (' + num(g('S13', top[1], u) / tot * 100, 1) + ' %) y ' + D.nombres.funciones[top[2]].toLowerCase() + ' (' + num(g('S13', top[2], u) / tot * 100, 1) + ' %). Solo las pensiones de jubilación suponen ' + mio(g('S13', 'GF1002', u)) + '.'],
      ['¿Cuánto gasto público hay por habitante?', 'Unos ' + num(hab, 0) + ' euros por persona en ' + u + ', es decir, ' + num(hab / 12, 0) + ' euros al mes.'],
      ['¿España gasta más o menos que la media europea?', 'En ' + yUe + ' el gasto público español fue del ' + num(D.ue.pc_pib.ES.TOTAL[yUe], 1) + ' % del PIB, frente al ' + num(D.ue.pc_pib.EU27_2020.TOTAL[yUe], 1) + ' % de la media de la UE-27.'],
      ['¿Cuánta deuda pública tiene España?', 'Al cierre de ' + dU + ' la deuda de las administraciones públicas era de ' + mio(D.deuda.deuda_mio[dU]) + ', el ' + num(D.deuda.deuda_pib[dU], 1) + ' % del PIB, según el Protocolo de Déficit Excesivo.'],
      ['¿Cuánto se paga en intereses de la deuda?', 'En ' + dU + ' se pagaron ' + mio(D.deuda.intereses_mio[dU]) + ' en intereses, el ' + num(D.deuda.intereses_pib[dU], 1) + ' % del PIB.'],
      ['¿De dónde salen los datos?', 'De Eurostat, que publica la clasificación funcional del gasto (COFOG) y las cuentas de las administraciones con los datos que envía la IGAE, y de las fuentes presupuestarias del Ministerio de Hacienda. Cada cifra enlaza a su fuente en la sección de metodología.']
    ];
    $('faqBody').innerHTML = faqs.map(function (f) { return '<details><summary>' + esc(f[0]) + '</summary><p>' + esc(f[1]) + '</p></details>'; }).join('');
    $('faqLd').textContent = JSON.stringify({ '@context': 'https://schema.org', '@type': 'FAQPage', mainEntity: faqs.map(function (f) {
      return { '@type': 'Question', name: f[0], acceptedAnswer: { '@type': 'Answer', text: f[1] } }; }) });
  }

  // ------------------------------------------------------------------ controles
  function renderAll() {
    [renderTree, renderSankey, renderAdminEvo, renderEcon, renderEvo, renderCrec, renderIngGas, renderHab, renderUe, renderUeFun, renderDeuda, renderEspana]
      .forEach(function (fn) { try { fn(); } catch (e) { console.error(fn.name, e); } });
  }
  function controles() {
    document.querySelectorAll('.gp-seg').forEach(function (seg) {
      seg.addEventListener('click', function (ev) {
        var b = ev.target.closest('button'); if (!b) return;
        seg.querySelectorAll('button').forEach(function (x) { x.setAttribute('aria-pressed', x === b ? 'true' : 'false'); });
        var k = seg.getAttribute('data-ctrl');
        state[k] = b.getAttribute('data-v');
        ({ unidad: renderTree, unidadEvo: renderEvo, unidadUe: renderUe })[k]();
      });
    });
    [['anioTree', renderTree], ['anioSankey', renderSankey]].forEach(function (p) {
      var r = $(p[0]);
      r.min = M.anios[0]; r.max = M.ult; r.value = M.ult; state[p[0]] = M.ult;
      r.addEventListener('input', function () { state[p[0]] = Number(r.value); p[1](); });
    });
    var t;
    window.addEventListener('resize', function () { clearTimeout(t); t = setTimeout(function () { Object.keys(charts).forEach(function (k) { charts[k].resize(); }); }, 120); });
    new MutationObserver(function () { renderAll(); }).observe(document.documentElement, { attributes: true, attributeFilter: ['dark'] });
    // índice activo
    var links = document.querySelectorAll('.gp-toc a');
    var io = new IntersectionObserver(function (ents) {
      ents.forEach(function (e) { if (e.isIntersecting) links.forEach(function (l) { l.classList.toggle('is-on', l.getAttribute('href') === '#' + e.target.id); }); });
    }, { rootMargin: '-40% 0px -55% 0px' });
    document.querySelectorAll('.gp-sec').forEach(function (s) { io.observe(s); });
  }

  function init() {
    Promise.all([
      fetch('/gasto-publico-espana/data.json').then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }),
      fetch('/atalaya/data/gobiernos.json').then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; })
    ]).then(function (res) {
      D = res[0]; GOB = res[1];
      prepara();
      renderCabecera();
      controles();
      renderFuentes();
      renderFaq();
      renderAll();
    }).catch(function (e) {
      var el = $('err'); el.hidden = false; el.textContent = 'No se han podido cargar los datos (' + e.message + '). Prueba a recargar la página.';
    });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
