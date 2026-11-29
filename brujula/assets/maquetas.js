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

  /* ================= Pensiones ================= */
  function pensiones(m) {
    var p = m.pensiones; kpis(p.kpis); chartBase();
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
    var s = m.sindicatos; kpis(s.kpis); chartBase();
    chart('repr', { type: 'doughnut', data: { labels: s.representatividad.map(function (x) { return x.sindicato; }), datasets: [{ data: s.representatividad.map(function (x) { return x.pct; }), backgroundColor: PAL, borderColor: '#0d1322' }] }, options: { plugins: { legend: { position: 'right', labels: { boxWidth: 12 } } } } });
    chart('afil', { type: 'line', data: { labels: s.afiliacion.map(function (x) { return x.anio; }), datasets: [
      { label: 'CCOO (miles)', data: s.afiliacion.map(function (x) { return x.ccoo; }), borderColor: COL.bad, backgroundColor: COL.bad, tension: .25, pointRadius: 2 },
      { label: 'UGT (miles)', data: s.afiliacion.map(function (x) { return x.ugt; }), borderColor: COL.blue, backgroundColor: COL.blue, tension: .25, pointRadius: 2 }] }, options: { interaction: { mode: 'index', intersect: false } } });
    chart('huelga', { type: 'bar', data: { labels: s.huelgas.map(function (x) { return x.anio; }), datasets: [{ label: 'Jornadas perdidas (miles)', data: s.huelgas.map(function (x) { return x.jornadas_perdidas_miles; }), backgroundColor: COL.orange }] }, options: { plugins: { legend: { display: false } } } });
    $('#tb').innerHTML = s.tabla.map(function (x) { return '<tr><td>' + esc(x.sindicato) + '</td><td>' + esc(x.ambito) + '</td><td>' + n(x.afiliados_miles) + '</td><td>' + n(x.delegados_miles) + '</td><td>' + n(x.subvenciones_meur, 1) + '</td></tr>'; }).join('');
  }

  /* ================= Presupuestos ================= */
  function presupuestos(m) {
    var p = m.presupuestos; kpis(p.kpis); chartBase();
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
    var a = m.ayudas; kpis(a.kpis); chartBase();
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
    gasto_pc: { t: 'Gasto por habitante (€)', f: function (v) { return n(v) + ' €'; }, div: false }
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
        '<dt>Saldo</dt><dd class="' + cls(c.saldo_meur) + '">' + sg(c.saldo_meur) + ' M€</dd><dt>Aporta al conjunto</dt><dd>' + n(c.aportacion_pct, 1) + ' %</dd><dt>Recibe del conjunto</dt><dd>' + n(c.recepcion_pct, 1) + ' %</dd><dt>Ingresos por habitante</dt><dd>' + n(c.ingresos_pc) + ' €</dd><dt>Gasto por habitante</dt><dd>' + n(c.gasto_pc) + ' €</dd></dl>';
      chart('pol', { type: 'doughnut', data: { labels: c.gasto_por_politica.map(function (x) { return x.politica; }), datasets: [{ data: c.gasto_por_politica.map(function (x) { return x.meur; }), backgroundColor: PAL, borderColor: '#0d1322' }] }, options: { plugins: { legend: { position: 'right', labels: { boxWidth: 10, font: { size: 10 } } } } } });
    }
    chartBase();
    var top = T.ccaa.slice().sort(function (a, b) { return b.saldo_meur - a.saldo_meur; });
    kpis([{ etiqueta: 'Ingresos del conjunto', valor: n(T.total_ingresos_meur / 1000) + ' mil M€', nota: 'Suma de comunidades · muestra' }, { etiqueta: 'Gasto del conjunto', valor: n(T.total_gasto_meur / 1000) + ' mil M€', nota: 'Suma de comunidades · muestra' },
          { etiqueta: 'Más aporta (saldo)', valor: top[0].corto, nota: sg(top[0].saldo_meur) + ' M€' }, { etiqueta: 'Más recibe (saldo)', valor: top[top.length - 1].corto, nota: sg(top[top.length - 1].saldo_meur) + ' M€' }]);
    tabs('metricas', Object.keys(METRICAS).map(function (k) { return [k, METRICAS[k].t.split(' (')[0]]; }), function (k) { met = k; pinta(); }, 3);
    detalle(por['Comunidad de Madrid']);
  }

  /* ================= Arranque ================= */
  var page = document.body.getAttribute('data-page');
  var D = '/brujula/data/maquetas/';
  var cargas = { pensiones: ['muestra'], sindicatos: ['muestra'], presupuestos: ['muestra'], ayudas: ['muestra'], 'mapa-sedes': ['sedes', 'espana'], territorios: ['muestra', 'espana'] }[page] || [];
  var nombres = { muestra: 'muestra.json', sedes: 'sedes.json', espana: 'espana.geojson' };
  Promise.all(cargas.map(function (k) { return get(D + nombres[k]); })).then(function (d) {
    if (page === 'pensiones') pensiones(d[0]); else if (page === 'sindicatos') sindicatos(d[0]); else if (page === 'presupuestos') presupuestos(d[0]);
    else if (page === 'ayudas') ayudas(d[0]); else if (page === 'mapa-sedes') { chartBase(); sedes(d[0], d[1]); } else if (page === 'territorios') territorios(d[0], d[1]);
  }).catch(function (e) { var m = $('#err'); if (m) { m.hidden = false; m.textContent = 'No se pudieron cargar los datos: ' + e.message; } });
})();
