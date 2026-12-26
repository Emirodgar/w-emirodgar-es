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

  /* ================= Arranque ================= */
  var page = document.body.getAttribute('data-page');
  var D = '/brujula/data/maquetas/';
  if ($('#largoplazo')) get(D + 'muestra.json').then(inicioLargo).catch(function () {});  // sección de muestra dentro del panel inicial
  var cargas = { 'mapa-sedes': ['sedes', 'espana'] }[page] || [];
  var nombres = { muestra: 'muestra.json', sedes: 'sedes.json', espana: 'espana.geojson' };
  Promise.all(cargas.map(function (k) { return get(D + nombres[k]); })).then(function (d) {
    if (page === 'mapa-sedes') { chartBase(); sedes(d[0], d[1]); }
     
  }).catch(function (e) { var m = $('#err'); if (m) { m.hidden = false; m.textContent = 'No se pudieron cargar los datos: ' + e.message; } });
})();
