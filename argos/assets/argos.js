/* Argos (maqueta): paneles con datos FICTICIOS de /argos/data/*.json */
(function () {
  const $ = (s, r) => (r || document).querySelector(s);
  const NF = {};
  const n = (v, d = 0) => { if (v === null || v === undefined || isNaN(v)) return '–'; NF[d] = NF[d] || new Intl.NumberFormat('es-ES', { minimumFractionDigits: d, maximumFractionDigits: d }); return NF[d].format(v); };
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const get = u => fetch(u).then(r => { if (!r.ok) throw new Error(u + ' ' + r.status); return r.json(); });
  const COL = { acc: '#818cf8', blue: '#60a5fa', ok: '#34d399', bad: '#f87171', mut: '#8e9ab3', line: '#1c2740', amber: '#f5b942', violet: '#a78bfa', orange: '#fb923c', pink: '#f472b6' };
  const PAL = ['#818cf8', '#f5b942', '#34d399', '#f87171', '#a78bfa', '#fb923c', '#60a5fa', '#f472b6', '#a3e635', '#94a3b8'];
  const charts = {};
  const hex = c => [parseInt(c.slice(1, 3), 16), parseInt(c.slice(3, 5), 16), parseInt(c.slice(5, 7), 16)];
  const mezcla = (c1, c2, t) => { const a = hex(c1), b = hex(c2); t = Math.max(0, Math.min(1, t)); return 'rgb(' + [0, 1, 2].map(i => Math.round(a[i] + (b[i] - a[i]) * t)).join(',') + ')'; };
  const pill = (t, c) => '<span class="pill ' + (c || '') + '">' + esc(t) + '</span>';
  const sum = (a, f) => a.reduce((s, x) => s + (f ? f(x) : x), 0);

  function chartBase() { Chart.defaults.color = COL.mut; Chart.defaults.font.family = 'Inter, system-ui, sans-serif'; Chart.defaults.borderColor = COL.line; }
  function chart(id, cfg) {
    if (!$('#' + id)) return null;
    if (charts[id]) charts[id].destroy();
    cfg.options = Object.assign({ maintainAspectRatio: false }, cfg.options || {});
    charts[id] = new Chart($('#' + id), cfg); return charts[id];
  }
  const leg = { legend: { position: 'bottom', labels: { boxWidth: 10 } } };
  const noleg = { legend: { display: false } };
  function kpis(list) { $('#kpis').innerHTML = list.map(k => '<div class="kpi"><span>' + esc(k.e) + '</span><b>' + esc(k.v) + '</b><small>' + esc(k.n || '') + '</small></div>').join(''); }
  function tabs(id, labels, onSel, first) {
    const t = $('#' + id); if (!t) return; t.innerHTML = '';
    labels.forEach((l, i) => {
      const b = document.createElement('button'); b.type = 'button'; b.textContent = l[1]; b.setAttribute('aria-pressed', i === (first || 0) ? 'true' : 'false');
      b.onclick = () => { t.querySelectorAll('button').forEach(x => x.setAttribute('aria-pressed', 'false')); b.setAttribute('aria-pressed', 'true'); onSel(l[0]); };
      t.appendChild(b);
    });
    onSel(labels[first || 0][0]);
  }
  function tabla(id, cols, rows) {
    $('#' + id).innerHTML = '<thead><tr>' + cols.map(c => '<th>' + esc(c[0]) + '</th>').join('') + '</tr></thead><tbody>' +
      rows.map(r => '<tr>' + cols.map(c => '<td>' + c[1](r) + '</td>').join('') + '</tr>').join('') + '</tbody>';
  }
  const barra = (v, max, col) => '<div class="bar" style="width:70px;display:inline-block;vertical-align:middle"><i style="width:' + Math.max(2, Math.min(100, v / max * 100)) + '%;background:' + (col || 'var(--acc)') + '"></i></div> ' + n(v);
  const ficha = h => { const e = $('#det'); if (e) e.innerHTML = h; };
  const dl = rows => '<dl>' + rows.map(r => '<dt>' + esc(r[0]) + '</dt><dd>' + r[1] + '</dd>').join('') + '</dl>';

  /* ---------- mapa ---------- */
  let GEO = null;
  function mapa(id, o) {
    o = o || {};
    const m = L.map(id, { zoomControl: true, attributionControl: false, zoomSnap: .25, minZoom: o.min || 4.5, scrollWheelZoom: false });
    m._geo = L.geoJSON(GEO, { style: { fillColor: '#13203a', fillOpacity: 1, color: '#2c4268', weight: .6 }, interactive: false }).addTo(m);
    m.setView(o.c || [39.9, -3.7], o.z || 5.5);
    const C = L.control({ position: 'topright' });
    C.onAdd = () => {
      const b = L.DomUtil.create('button', 'btn orto'); b.type = 'button'; b.textContent = 'Ortofoto PNOA'; b.setAttribute('aria-pressed', 'false');
      L.DomEvent.disableClickPropagation(b);
      b.onclick = () => {
        if (m._orto) { m.removeLayer(m._orto); m._orto = null; b.setAttribute('aria-pressed', 'false'); m._geo.setStyle({ fillOpacity: 1, weight: .6 }); }
        else {
          m._orto = L.tileLayer.wms('https://www.ign.es/wms-inspire/pnoa-ma', { layers: 'OI.OrthoimageCoverage', format: 'image/jpeg', attribution: 'Ortofoto PNOA © IGN' }).addTo(m);
          m._orto.bringToBack(); b.setAttribute('aria-pressed', 'true'); m._geo.setStyle({ fillOpacity: 0, weight: 1.2 });
        }
      };
      return b;
    };
    C.addTo(m);
    return m;
  }
  const tip = (l, h) => l.bindTooltip(h, { sticky: true, className: 'tip' });
  function dot(lat, lon, color, r, h, o) { const l = L.circleMarker([lat, lon], Object.assign({ radius: r, color: '#0a0f1c', weight: 1, fillColor: color, fillOpacity: .9 }, o || {})); if (h) tip(l, h); return l; }
  function icono(lat, lon, color, forma, h, pulso) {
    const l = L.marker([lat, lon], { icon: L.divIcon({ className: 'mk', html: '<i class="sh-' + forma + (pulso ? ' pulso' : '') + '" style="background:' + color + ';color:' + color + '"></i>', iconSize: [14, 14] }) });
    if (h) tip(l, h); return l;
  }
  /* casillas para activar capas */
  function chips(id, defs, mapa_) {
    const box = $('#' + id); if (!box) return; box.innerHTML = '';
    defs.forEach(d => {
      const lb = document.createElement('label'); lb.className = 'chipc';
      lb.innerHTML = '<input type="checkbox"' + (d.off ? '' : ' checked') + '><i style="background:' + d.color + '"></i>' + esc(d.t) + (d.n !== undefined ? ' <small>' + n(d.n) + '</small>' : '');
      const cb = lb.firstChild; if (!d.off) d.g.addTo(mapa_);
      cb.onchange = () => { cb.checked ? d.g.addTo(mapa_) : mapa_.removeLayer(d.g); };
      box.appendChild(lb);
    });
  }
  function leyenda(h) { const e = $('#ley'); if (e) e.innerHTML = h; }
  const km = (a, b, c, d) => { const r = Math.PI / 180, x = (c - a) * r, y = (d - b) * r * Math.cos((a + c) / 2 * r); return Math.sqrt(x * x + y * y) * 6371; };

  /* ---------- imagen térmica simulada (lo que devolvería el sensor IR) ---------- */
  function termica(cv, tipo, temp) {
    const w = cv.width = 220, h = cv.height = 150, x = cv.getContext('2d'), img = x.createImageData(w, h);
    const persona = /Persona/.test(tipo), roca = /Roca|Hoguera|objeto/.test(tipo);
    const ax = persona ? 7 : roca ? 14 : 24, ay = persona ? 24 : roca ? 14 : 12, hot = Math.max(0, Math.min(1, (temp - 12) / 26));
    const pal = t => t < .33 ? [t * 3 * 60, 0, 40 + t * 3 * 120] : t < .66 ? [60 + (t - .33) * 3 * 190, (t - .33) * 3 * 70, 160 - (t - .33) * 3 * 150] : [250, 70 + (t - .66) * 3 * 185, 10 + (t - .66) * 3 * 120];
    let s = 7;
    const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647;
    for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) {
      const d = Math.pow((i - w / 2) / ax, 2) + Math.pow((j - h / 2) / ay, 2);
      let t = .16 + .08 * Math.sin(i / 17 + j / 11) + rnd() * .05 + Math.exp(-d) * (.35 + hot * .5);
      const c = pal(Math.min(1, t)), k = (j * w + i) * 4; img.data[k] = c[0]; img.data[k + 1] = c[1]; img.data[k + 2] = c[2]; img.data[k + 3] = 255;
    }
    x.putImageData(img, 0, 0);
    x.strokeStyle = '#818cf8'; x.lineWidth = 1.5; x.strokeRect(w / 2 - ax * 1.6, h / 2 - ay * 1.5, ax * 3.2, ay * 3);
    x.fillStyle = '#818cf8'; x.font = '10px JetBrains Mono, monospace'; x.fillText(tipo.slice(0, 26) + ' ' + temp + ' °C', 6, 12);
  }

  /* ================= Centro de mando ================= */
  function centro(d) {
    const F = d[0], D = d[1], I = d[2], X = d[3], V = d[4], fl = F.flota;
    const vuelo = fl.filter(x => x.estado === 'En vuelo'), act = D.casos.filter(c => /activa/.test(c.estado)), inc = I.incendios.filter(c => c.estado === 'Activo');
    const crit = X.activos.filter(a => a.sev === 'Crítica'), pend = V.nidos.filter(x => x.estado !== 'Retirado');
    kpis([{ e: 'Drones en vuelo', v: vuelo.length + ' / ' + fl.length, n: 'flota operativa' }, { e: 'Búsquedas activas', v: n(act.length), n: 'personas desaparecidas' },
      { e: 'Incendios activos', v: n(inc.length), n: 'con vigilancia aérea' }, { e: 'Hallazgos críticos', v: n(crit.length), n: 'infraestructuras' },
      { e: 'Nidos de avispa pendientes', v: n(pend.length), n: 'detectados sin retirar' }, { e: 'Horas de vuelo hoy', v: '214', n: 'toda España · muestra' }]);
    const m = mapa('mapa');
    const g1 = L.layerGroup(fl.filter(x => x.lat).map(x => icono(x.lat, x.lon, x.estado === 'En vuelo' ? COL.acc : x.estado === 'Mantenimiento' ? COL.bad : COL.mut, 'tr', '<b>' + x.id + '</b> · ' + x.modelo + '<br>' + x.estado + (x.mision ? ' · ' + x.mision : '') + '<br>Batería ' + x.bateria + ' %', x.estado === 'En vuelo')));
    const g2 = L.layerGroup(act.map(c => icono(c.lat, c.lon, COL.bad, 'ci', '<b>' + c.id + '</b><br>' + esc(c.perfil) + '<br>' + esc(c.lugar), true)));
    const g3 = L.layerGroup(inc.map(c => icono(c.lat, c.lon, COL.orange, 'di', '<b>' + esc(c.n) + '</b><br>' + c.ha + ' ha · ' + c.medios + ' medios', true)));
    const g4 = L.layerGroup(crit.map(c => icono(c.lat, c.lon, COL.pink, 'sq', '<b>' + esc(c.activo) + '</b><br>' + esc(c.hallazgo))));
    chips('chips', [{ t: 'Drones', color: COL.acc, g: g1, n: fl.length }, { t: 'Búsquedas', color: COL.bad, g: g2, n: act.length }, { t: 'Incendios', color: COL.orange, g: g3, n: inc.length }, { t: 'Hallazgos críticos', color: COL.pink, g: g4, n: crit.length }], m);
    leyenda('<b style="color:#e8ebf3">Leyenda</b><br><span style="color:#818cf8">▲</span> Dron en vuelo · <span style="color:#8e9ab3">▲</span> en tierra<br><span style="color:#f87171">●</span> Búsqueda · <span style="color:#fb923c">◆</span> Incendio · <span style="color:#f472b6">■</span> Hallazgo');
    const ev = [['13:42', 'ARG-014 detecta firma térmica compatible con persona', 'Caso D-2611-0417 · Candeleda', 'bad'], ['13:36', 'Nuevo nido de Vespa velutina a 18 m de altura', 'Gijón · prioridad alta', 'warn'],
      ['13:21', 'Foco activo en Las Médulas: 140 ha, viento 31 km/h NO', 'Cuadrilla + 2 helicópteros', 'bad'], ['13:08', 'Punto caliente en aislador de línea de 400 kV', 'Tramo Almaraz–Guadalupe', 'warn'],
      ['12:55', 'Aforo estimado del Metropolitano supera el 100 %', 'Densidad 4,8 pers./m² en grada sur', 'warn'], ['12:40', 'Parcela P0132: cultivo detectado ≠ declarado en la PAC', 'Remitida a inspección', ''],
      ['12:12', 'Retención de 11 km en A-6 por accidente', 'Dron de atestados en camino', 'warn'], ['11:50', 'ARG-027 vuelve a base por viento (racha 46 km/h)', 'Misión reprogramada', ''],
      ['11:31', 'Cartografiado 3D de escena completado (1 840 imágenes)', 'Atestado AT-2611-0932', 'ok'], ['11:05', 'Caso D-2611-0398 localizado con vida', 'Menor entregado a su familia', 'ok']];
    $('#feed').innerHTML = ev.map(e => '<li><span class="hora">' + e[0] + '</span><span><b>' + esc(e[1]) + '</b><br><small>' + esc(e[2]) + '</small></span><i class="pt ' + e[3] + '"></i></li>').join('');
    chartBase();
    chart('c1', { type: 'bar', data: { labels: F.misiones_tipo.map(x => x.tipo), datasets: [{ data: F.misiones_tipo.map(x => x.n), backgroundColor: COL.acc }] }, options: { indexAxis: 'y', plugins: noleg } });
    chart('c2', { type: 'bar', data: { labels: F.horas_mes.map(x => x.mes), datasets: [{ label: 'Horas de vuelo', data: F.horas_mes.map(x => x.horas), backgroundColor: 'rgba(129,140,248,.65)' }] }, options: { plugins: noleg } });
    const est = {}; fl.forEach(x => est[x.estado] = (est[x.estado] || 0) + 1);
    chart('c3', { type: 'doughnut', data: { labels: Object.keys(est), datasets: [{ data: Object.values(est), backgroundColor: PAL, borderColor: '#0d1322' }] }, options: { plugins: leg } });
  }

  /* ================= Mapa de recursos ================= */
  const TIPOS = { '112': ['Centros 112', '#818cf8', 'ci'], UME: ['UME', '#f5b942', 'di'], naval: ['Bases navales', '#60a5fa', 'sq'], aerea: ['Bases aéreas', '#a78bfa', 'tr'], helipuerto: ['Helipuertos', '#f472b6', 'ci'],
    pista: ['Pistas y bases de helicópteros', '#fb923c', 'tr'], policia: ['Policía Nacional / local', '#fde047', 'sq'], gc: ['Guardia Civil', '#34d399', 'sq'], bomberos: ['Bomberos', '#f87171', 'di'] };
  function recursos(d) {
    const R = d[0].recursos, c = {}; R.forEach(r => c[r.t] = (c[r.t] || 0) + 1);
    kpis([{ e: 'Recursos cartografiados', v: n(R.length), n: 'ubicaciones aproximadas' }, { e: 'Centros 112', v: c['112'], n: 'uno por comunidad y ciudad autónoma' }, { e: 'Base UME', v: c.UME, n: 'cuartel general y BIEM' },
      { e: 'Helipuertos y pistas', v: c.helipuerto + c.pista, n: 'hospitalarios, forestales y bases' }, { e: 'Policía y Guardia Civil', v: c.policia + c.gc, n: 'jefaturas, comisarías, comandancias' }]);
    const m = mapa('mapa'), defs = [], objetivo = L.layerGroup().addTo(m);
    Object.keys(TIPOS).forEach(k => {
      const t = TIPOS[k], g = L.layerGroup(R.filter(r => r.t === k).map(r => icono(r.lat, r.lon, t[1], t[2], '<b>' + esc(r.n) + '</b>').on('click', e => { L.DomEvent.stop(e); cerca(r.lat, r.lon, r.n); })));
      defs.push({ t: t[0], color: t[1], g, n: c[k], off: false });
    });
    chips('chips', defs, m);
    function cerca(lat, lon, nombre) {
      objetivo.clearLayers(); L.circleMarker([lat, lon], { radius: 16, color: '#fff', weight: 1.5, fill: false, dashArray: '3 3' }).addTo(objetivo);
      const filas = Object.keys(TIPOS).map(k => { let b = null, bd = 1e9; R.forEach(r => { if (r.t === k && r.n !== nombre) { const dd = km(lat, lon, r.lat, r.lon); if (dd < bd) { bd = dd; b = r; } } }); return b ? [TIPOS[k][0], bd, b.n] : null; }).filter(Boolean);
      ficha('<h3>' + esc(nombre || 'Punto seleccionado') + '</h3><p class="sub">' + n(lat, 4) + ', ' + n(lon, 4) + '</p><table class="t cerca"><tbody>' +
        filas.map(f => '<tr><td>' + esc(f[0]) + '<br><small>' + esc(f[2]) + '</small></td><td>' + n(f[1], 1) + ' km<br><small>≈ ' + Math.max(1, Math.round(f[1] / 2.2)) + ' min en helicóptero</small></td></tr>').join('') + '</tbody></table>');
    }
    m.on('click', e => cerca(e.latlng.lat, e.latlng.lng, ''));
    leyenda('<b style="color:#e8ebf3">Haz clic</b> en el mapa o en un recurso para ver qué tiene más cerca.');
    chartBase();
    chart('c1', { type: 'bar', data: { labels: Object.keys(TIPOS).map(k => TIPOS[k][0]), datasets: [{ data: Object.keys(TIPOS).map(k => c[k] || 0), backgroundColor: Object.keys(TIPOS).map(k => TIPOS[k][1]) }] }, options: { indexAxis: 'y', plugins: noleg } });
  }

  /* ================= Flota y espacio aéreo ================= */
  function flota(d) {
    const F = d[0], fl = F.flota, vuelo = fl.filter(x => x.estado === 'En vuelo').length;
    kpis([{ e: 'Drones en la flota', v: fl.length, n: 'todas las unidades · muestra' }, { e: 'En vuelo ahora', v: vuelo, n: 'telemetría en directo (simulada)' }, { e: 'Batería media', v: n(sum(fl, x => x.bateria) / fl.length) + ' %', n: 'sobre toda la flota' },
      { e: 'Revisión vencida', v: fl.filter(x => x.mant_en_dias < 0).length, n: 'mantenimiento preventivo' }, { e: 'Bases aptas para volar', v: F.meteo.filter(x => x.estado === 'apto').length + ' / ' + F.meteo.length, n: 'viento, visibilidad, lluvia, índice Kp' }]);
    const m = mapa('mapa'), col = x => x.estado === 'En vuelo' ? COL.acc : x.estado === 'Mantenimiento' ? COL.bad : COL.mut;
    const g1 = L.layerGroup(fl.map(x => icono(x.lat, x.lon, col(x), 'tr', '<b>' + x.id + '</b> · ' + x.modelo + '<br>' + esc(x.unidad) + '<br>' + x.estado + ' · batería ' + x.bateria + ' %', x.estado === 'En vuelo')));
    const ZC = { Aeropuerto: '#f87171', 'Infraestructura crítica': '#f472b6', 'Espacio protegido': '#34d399', 'Zona militar': '#f5b942' };
    const g2 = L.layerGroup(F.zonas.map(z => L.circle([z.lat, z.lon], { radius: z.r_km * 1000, color: ZC[z.tipo], weight: 1, fillColor: ZC[z.tipo], fillOpacity: .18 }).bindTooltip('<b>' + esc(z.n) + '</b><br>' + z.tipo + ' · radio ' + z.r_km + ' km<br>Vuelo con autorización previa', { className: 'tip', sticky: true })));
    chips('chips', [{ t: 'Drones', color: COL.acc, g: g1, n: fl.length }, { t: 'Zonas restringidas (UAS)', color: '#f87171', g: g2, n: F.zonas.length }], m);
    leyenda('<b style="color:#e8ebf3">Espacio aéreo</b><br><span style="color:#f87171">●</span> Aeropuerto · <span style="color:#f472b6">●</span> Infraestructura crítica<br><span style="color:#34d399">●</span> Espacio protegido · <span style="color:#f5b942">●</span> Zona militar');
    chartBase();
    const est = {}; fl.forEach(x => est[x.estado] = (est[x.estado] || 0) + 1);
    chart('c1', { type: 'doughnut', data: { labels: Object.keys(est), datasets: [{ data: Object.values(est), backgroundColor: PAL, borderColor: '#0d1322' }] }, options: { plugins: leg } });
    tabla('meteo', [['Base', x => esc(x.base)], ['Viento', x => x.viento_kmh + ' (r. ' + x.racha_kmh + ')'], ['Visib.', x => x.vis_km + ' km'], ['Lluvia', x => x.lluvia_mmh + ' mm/h'], ['Kp', x => x.kp], ['Vuelo', x => pill(x.estado, x.estado === 'apto' ? 'ok' : x.estado === 'limitado' ? 'warn' : 'bad')]], F.meteo);
    const ests = ['Todos'].concat(Object.keys(est));
    tabs('ftabs', ests.map(e => [e, e]), s => {
      tabla('flota', [['ID', x => '<b>' + x.id + '</b>'], ['Modelo', x => esc(x.modelo)], ['Unidad', x => esc(x.unidad)], ['Estado', x => pill(x.estado, x.estado === 'En vuelo' ? 'ok' : x.estado === 'Mantenimiento' ? 'bad' : '')],
        ['Misión', x => esc(x.mision || '–')], ['Batería', x => barra(x.bateria, 100, x.bateria < 25 ? COL.bad : COL.acc) + ' %'], ['Altura', x => x.altura_m ? x.altura_m + ' m' : '–'], ['Señal', x => x.senal_dbm + ' dBm'],
        ['Sat. GNSS', x => x.gnss_sats], ['Horas', x => n(x.horas_total, 0)], ['Revisión', x => x.mant_en_dias < 0 ? pill('vencida ' + (-x.mant_en_dias) + ' d', 'bad') : 'en ' + x.mant_en_dias + ' d']],
        fl.filter(x => s === 'Todos' || x.estado === s));
    });
  }

  /* ================= Desaparecidos ================= */
  function desaparecidos(d) {
    const D = d[0], act = D.casos.filter(c => /activa/.test(c.estado)), cel = D.celdas;
    kpis([{ e: 'Búsquedas activas', v: act.length, n: 'de ' + D.casos.length + ' casos recientes' }, { e: 'Área barrida (caso 0417)', v: n(cel.filter(c => c.cob > 40).length * .0042 * 111 * .0055 * 111 * .8, 1) + ' km²', n: 'cobertura > 40 %' },
      { e: 'Detecciones térmicas', v: D.detecciones.length, n: D.detecciones.filter(x => /Persona/.test(x.tipo)).length + ' compatibles con persona' }, { e: 'Descartadas por IA', v: D.detecciones.filter(x => /autom/.test(x.estado)).length, n: 'fauna y ganado' },
      { e: 'Localizados en < 24 h', v: '82 %', n: 'con apoyo de dron · muestra' }]);
    const m = mapa('mapa', { c: D.centro, z: 13.5, min: 5 });
    const gc = L.layerGroup().addTo(m);
    function celdas(modo) {
      gc.clearLayers();
      cel.forEach(c => { const v = modo === 'cob' ? c.cob : c.prob, col = modo === 'cob' ? mezcla('#0a0f1c', '#818cf8', v / 100) : mezcla('#0a0f1c', '#f43f5e', v / 100);
        tip(L.rectangle([[c.lat - .0021, c.lon - .00275], [c.lat + .0021, c.lon + .00275]], { weight: .4, color: '#0a0f1c', fillColor: col, fillOpacity: .62 }), modo === 'cob' ? 'Cobertura del barrido: ' + c.cob + ' %' : 'Probabilidad de presencia: ' + c.prob + ' %').addTo(gc); });
      leyenda('<b style="color:#e8ebf3">' + (modo === 'cob' ? 'Cobertura del barrido' : 'Probabilidad de presencia') + '</b><div class="esc" style="background:linear-gradient(90deg,#0a0f1c,' + (modo === 'cob' ? '#818cf8' : '#f43f5e') + ')"></div><div class="rng"><span>0 %</span><span>100 %</span></div>' + (modo === 'prob' ? 'Modelo de comportamiento + terreno + última posición conocida' : 'Celdas de 450 × 460 m con huella de vuelo'));
    }
    tabs('capas', [['cob', 'Cobertura'], ['prob', 'Probabilidad']], celdas);
    const gr = L.layerGroup([L.polyline(D.rutas_vuelo[0], { color: '#818cf8', weight: 1.5, dashArray: '5 4', opacity: .8 }), icono(D.ultima_posicion.lat, D.ultima_posicion.lon, '#fde047', 'di', '<b>Última posición conocida</b><br>' + D.ultima_posicion.hora)]).addTo(m);
    const gd = L.layerGroup(D.detecciones.map(x => { const p = /Persona/.test(x.tipo); return dot(x.lat, x.lon, p ? COL.bad : COL.mut, p ? 9 : 5, '<b>' + x.id + ' · ' + esc(x.tipo) + '</b><br>Confianza ' + n(x.conf * 100) + ' %', p ? { weight: 2, color: '#fff' } : {}).on('click', () => det(x)); })).addTo(m);
    chips('chips', [{ t: 'Detecciones térmicas', color: COL.bad, g: gd, n: D.detecciones.length }, { t: 'Ruta de vuelo y última posición', color: '#fde047', g: gr }], m);
    function det(x) {
      ficha('<h3>' + x.id + ' · ' + esc(x.tipo) + '</h3><canvas id="th" class="th"></canvas>' + dl([['Confianza del modelo', n(x.conf * 100) + ' %'], ['Temperatura aparente', n(x.temp_c, 1) + ' °C'], ['Hora', x.hora], ['Estado', esc(x.estado)], ['Posición', n(x.lat, 5) + ', ' + n(x.lon, 5)]]) +
        '<p class="sub">Imagen térmica simulada. No se realiza reconocimiento facial: solo detección de silueta y temperatura.</p>');
      termica($('#th'), x.tipo, x.temp_c);
    }
    det(D.detecciones[0]);
    tabla('casos', [['Caso', x => '<b>' + x.id + '</b>'], ['Perfil', x => esc(x.perfil)], ['Lugar', x => esc(x.lugar)], ['Estado', x => pill(x.estado, /ocaliz/.test(x.estado) ? 'ok' : /activa/.test(x.estado) ? 'warn' : '')], ['Horas', x => x.horas], ['Drones', x => x.drones]], D.casos);
    tabla('dets', [['ID', x => x.id], ['Clasificación', x => esc(x.tipo)], ['Confianza', x => barra(x.conf * 100, 100, /Persona/.test(x.tipo) ? COL.bad : COL.mut) + ' %'], ['Temp.', x => n(x.temp_c, 1) + ' °C'], ['Hora', x => x.hora], ['Estado', x => pill(x.estado, /Verificada/.test(x.estado) ? 'ok' : /Pendiente/.test(x.estado) ? 'warn' : '')]], D.detecciones);
    chartBase();
    chart('c1', { type: 'line', data: { labels: D.curva.map(x => x.h + ' h'), datasets: [{ label: 'Con dron térmico', data: D.curva.map(x => x.con), borderColor: COL.acc, backgroundColor: COL.acc, tension: .3 }, { label: 'Solo equipos terrestres', data: D.curva.map(x => x.sin), borderColor: COL.mut, backgroundColor: COL.mut, tension: .3, borderDash: [5, 4] }] }, options: { plugins: leg, scales: { y: { title: { display: true, text: '% localizados' } } } } });
    chart('c2', { type: 'bar', data: { labels: D.perfiles.map(x => x.perfil), datasets: [{ label: '% localizados en 24 h', data: D.perfiles.map(x => x.loc_24h), backgroundColor: COL.ok }] }, options: { indexAxis: 'y', plugins: noleg } });
  }

  /* ================= Agro ================= */
  function agro(d) {
    const A = d[0], P = A.parcelas, ha = sum(P, x => x.ha), al = P.filter(x => x.alerta), pac = P.filter(x => x.alerta === 'Incongruencia PAC');
    kpis([{ e: 'Superficie sobrevolada', v: n(ha) + ' ha', n: P.length + ' parcelas · 12 comarcas' }, { e: 'NDVI medio', v: n(sum(P, x => x.ndvi) / P.length, 2), n: 'vigor de la vegetación' }, { e: 'Parcelas con alerta', v: al.length, n: 'estrés, plaga, helada, PAC' },
      { e: 'Incongruencias PAC', v: pac.length, n: 'cultivo detectado ≠ declarado' }, { e: 'Indicios ilícitos', v: A.ilicitos.length, n: 'cannabis, invernaderos, pozos, balsas' }]);
    const m = mapa('mapa', { c: [39.2, -3.2], z: 5.5 }), gp = L.layerGroup().addTo(m);
    const CC = {}; A.cultivos.forEach(c => CC[c.c] = c.color);
    function pinta(modo) {
      gp.clearLayers();
      P.forEach(p => { const col = modo === 'cult' ? CC[p.cultivo] : modo === 'ndvi' ? mezcla('#f87171', '#34d399', (p.ndvi - .2) / .65) : (p.alerta ? COL.bad : '#2f4a6b');
        dot(p.lat, p.lon, col, Math.sqrt(p.ha) * .9 + 3, '<b>' + p.id + '</b> · ' + p.cultivo + '<br>' + p.ha + ' ha · NDVI ' + p.ndvi + (p.alerta ? '<br>⚠ ' + p.alerta : '')).on('click', () => fp(p)).addTo(gp); });
      leyenda(modo === 'cult' ? '<b style="color:#e8ebf3">Cultivo detectado</b>' + A.cultivos.map(c => '<br><span style="color:' + c.color + '">●</span> ' + c.c).join('') : modo === 'ndvi' ? '<b style="color:#e8ebf3">NDVI</b><div class="esc" style="background:linear-gradient(90deg,#f87171,#34d399)"></div><div class="rng"><span>0,2</span><span>0,85</span></div>' : '<b style="color:#e8ebf3">Alertas</b><br><span style="color:#f87171">●</span> Parcela con alerta<br><span style="color:#2f4a6b">●</span> Sin incidencias');
    }
    tabs('capas', [['cult', 'Cultivo'], ['ndvi', 'NDVI'], ['alt', 'Alertas']], pinta);
    const gi = L.layerGroup(A.ilicitos.map(x => icono(x.lat, x.lon, x.color, 'di', '<b>' + esc(x.tipo) + '</b><br>Confianza ' + n(x.conf * 100) + ' % · ' + x.estado)));
    chips('chips', [{ t: 'Indicios ilícitos / medioambientales', color: '#f87171', g: gi, n: A.ilicitos.length, off: true }], m);
    function fp(p) { ficha('<h3>' + p.id + ' · ' + esc(p.cultivo) + '</h3><p class="sub">' + esc(p.zona) + '</p>' + dl([['Superficie', n(p.ha, 1) + ' ha'], ['NDVI', p.ndvi], ['Estrés hídrico', p.estres + ' %'], ['Humedad del suelo', p.humedad + ' %'], ['Cultivo declarado (PAC)', esc(p.declarado)], ['Alerta', p.alerta ? pill(p.alerta, 'warn') : '–']])); }
    fp(al[0] || P[0]);
    chartBase();
    const por = {}; P.forEach(p => por[p.cultivo] = (por[p.cultivo] || 0) + p.ha);
    chart('c1', { type: 'doughnut', data: { labels: Object.keys(por), datasets: [{ data: Object.values(por).map(v => Math.round(v)), backgroundColor: Object.keys(por).map(k => CC[k]), borderColor: '#0d1322' }] }, options: { plugins: leg } });
    chart('c2', { type: 'line', data: { labels: A.ndvi.map(x => x.sem), datasets: [{ label: 'Cereal', data: A.ndvi.map(x => x.cereal), borderColor: '#d9b44a', pointRadius: 0, tension: .3 }, { label: 'Olivar', data: A.ndvi.map(x => x.olivar), borderColor: '#7aa35a', pointRadius: 0, tension: .3 }, { label: 'Maíz', data: A.ndvi.map(x => x.maiz), borderColor: COL.ok, pointRadius: 0, tension: .3 }] }, options: { plugins: leg, interaction: { mode: 'index', intersect: false }, scales: { y: { title: { display: true, text: 'NDVI' } } } } });
    tabla('tabla', [['Parcela', x => '<b>' + x.id + '</b>'], ['Comarca', x => esc(x.zona)], ['Cultivo', x => esc(x.cultivo)], ['Declarado', x => esc(x.declarado)], ['Ha', x => n(x.ha, 1)], ['NDVI', x => x.ndvi], ['Alerta', x => pill(x.alerta, x.alerta === 'Incongruencia PAC' ? 'bad' : 'warn')]], al.slice(0, 40));
  }

  /* ================= Vespa velutina ================= */
  function vespa(d) {
    const V = d[0], N = V.nidos, det = sum(V.mensual, x => x.detectados), ret = sum(V.mensual, x => x.retirados);
    kpis([{ e: 'Nidos detectados (año)', v: n(det), n: 'por visión artificial en vuelo' }, { e: 'Retirados', v: n(ret / det * 100) + ' %', n: n(ret) + ' nidos' }, { e: 'Pendientes de retirada', v: N.filter(x => x.estado !== 'Retirado').length, n: 'en la muestra cartografiada' },
      { e: 'Altura media del nido', v: n(sum(N, x => x.altura_m) / N.length, 1) + ' m', n: 'estimada con fotogrametría' }, { e: 'Cerca de colmenas', v: N.filter(x => x.colmenas_cerca > 0).length, n: 'a menos de 500 m' }]);
    const m = mapa('mapa', { c: [42.2, -4.5], z: 6 }), gp = L.layerGroup().addTo(m);
    const ES = { Detectado: COL.bad, 'Retirada programada': COL.amber, Retirado: '#3a7d63' }, PR = { Alta: COL.bad, Media: COL.amber, Baja: COL.ok }, TP = { Primario: COL.violet, Secundario: COL.acc };
    function pinta(modo) {
      gp.clearLayers();
      N.forEach(x => { const col = modo === 'est' ? ES[x.estado] : modo === 'pri' ? PR[x.prioridad] : TP[x.tipo];
        dot(x.lat, x.lon, col, 4.5, '<b>' + x.id + '</b> · nido ' + x.tipo.toLowerCase() + '<br>' + x.arbol + ' · ' + x.altura_m + ' m · ' + x.diam_cm + ' cm<br>' + x.estado).on('click', () => fn(x)).addTo(gp); });
      const K = modo === 'est' ? ES : modo === 'pri' ? PR : TP;
      leyenda('<b style="color:#e8ebf3">' + (modo === 'est' ? 'Estado' : modo === 'pri' ? 'Prioridad' : 'Tipo de nido') + '</b>' + Object.keys(K).map(k => '<br><span style="color:' + K[k] + '">●</span> ' + k).join(''));
    }
    tabs('capas', [['est', 'Estado'], ['pri', 'Prioridad'], ['tip', 'Tipo']], pinta);
    const gz = L.layerGroup(V.zonas.map(z => L.circle([z.lat, z.lon], { radius: 20000 + z.detectados * 55, color: COL.amber, weight: 1, fillColor: COL.amber, fillOpacity: .12 }).bindTooltip('<b>' + esc(z.zona) + '</b><br>' + n(z.detectados) + ' nidos detectados', { className: 'tip' })));
    chips('chips', [{ t: 'Focos de expansión', color: COL.amber, g: gz, n: V.zonas.length, off: true }], m);
    function fn(x) { ficha('<h3>' + x.id + ' · nido ' + x.tipo.toLowerCase() + '</h3><p class="sub">' + esc(x.zona) + '</p>' + dl([['Soporte', esc(x.arbol)], ['Altura', x.altura_m + ' m'], ['Diámetro', x.diam_cm + ' cm'], ['Confianza del detector', n(x.conf * 100) + ' %'], ['Colmenas a < 500 m', x.colmenas_cerca], ['Prioridad', pill(x.prioridad, x.prioridad === 'Alta' ? 'bad' : x.prioridad === 'Media' ? 'warn' : 'ok')], ['Estado', esc(x.estado)]])); }
    fn(N.filter(x => x.prioridad === 'Alta')[0]);
    chartBase();
    chart('c1', { data: { labels: V.mensual.map(x => x.mes), datasets: [{ type: 'bar', label: 'Detectados', data: V.mensual.map(x => x.detectados), backgroundColor: 'rgba(245,185,66,.6)' }, { type: 'line', label: 'Retirados', data: V.mensual.map(x => x.retirados), borderColor: COL.ok, backgroundColor: COL.ok, tension: .3 }] }, options: { plugins: leg, interaction: { mode: 'index', intersect: false } } });
    chart('c2', { type: 'bar', data: { labels: V.anual.map(x => x.anio), datasets: [{ label: 'Nidos retirados en España', data: V.anual.map(x => x.nidos), backgroundColor: COL.amber }] }, options: { plugins: noleg } });
    const z = V.zonas.slice().sort((a, b) => b.detectados - a.detectados);
    chart('c3', { type: 'bar', data: { labels: z.map(x => x.zona), datasets: [{ data: z.map(x => x.detectados), backgroundColor: COL.acc }] }, options: { indexAxis: 'y', plugins: noleg } });
    tabla('tabla', [['Nido', x => '<b>' + x.id + '</b>'], ['Zona', x => esc(x.zona)], ['Soporte', x => esc(x.arbol)], ['Altura', x => x.altura_m + ' m'], ['Diám.', x => x.diam_cm + ' cm'], ['Colmenas cerca', x => x.colmenas_cerca], ['Prioridad', x => pill(x.prioridad, 'bad')], ['Estado', x => esc(x.estado)]],
      N.filter(x => x.prioridad === 'Alta' && x.estado !== 'Retirado').sort((a, b) => b.colmenas_cerca - a.colmenas_cerca).slice(0, 14));
  }

  /* ================= Incendios y medio ambiente ================= */
  function incendios(d) {
    const I = d[0], act = I.incendios.filter(x => x.estado === 'Activo');
    kpis([{ e: 'Incendios activos', v: act.length, n: n(sum(act, x => x.ha)) + ' ha afectadas' }, { e: 'Focos térmicos', v: n(sum(I.incendios, x => x.focos.length)), n: 'píxeles > 300 °C del dron' }, { e: 'Provincias en riesgo extremo', v: I.riesgo.filter(x => x.idx > 80).length, n: 'índice de 0 a 100' },
      { e: 'Indicios medioambientales', v: I.ambiente.length, n: 'vertederos, vertidos, furtivismo' }, { e: 'Sin inspeccionar', v: I.ambiente.filter(x => x.est === 'Nuevo').length, n: 'pendientes de verificación' }]);
    const m = mapa('mapa', { c: [40.2, -4.5], z: 5.75 });
    const gr = L.layerGroup(I.riesgo.map(r => dot(r.lat, r.lon, mezcla('#34d399', '#f87171', r.idx / 100), 11, '<b>' + esc(r.prov) + '</b><br>Riesgo de incendio: ' + r.idx + '/100', { fillOpacity: .5, weight: 0 }))).addTo(m);
    const gi = L.layerGroup(I.incendios.map(x => L.layerGroup(x.focos.map(f => dot(f[0], f[1], f[2] > 600 ? '#fef08a' : COL.orange, 3, null, { fillOpacity: .85, weight: 0 })).concat([icono(x.lat, x.lon, x.estado === 'Activo' ? COL.bad : COL.mut, 'di', '<b>' + esc(x.n) + '</b><br>' + x.ha + ' ha · ' + x.estado + '<br>Viento ' + x.viento + ' km/h ' + x.dir, x.estado === 'Activo')])))).addTo(m);
    const TA = {}; I.ambiente.forEach(a => TA[a.tipo] = a.color);
    const ga = L.layerGroup(I.ambiente.map(a => icono(a.lat, a.lon, a.color, 'sq', '<b>' + esc(a.tipo) + '</b><br>Confianza ' + n(a.conf * 100) + ' % · ' + a.est)));
    chips('chips', [{ t: 'Riesgo por provincia', color: COL.amber, g: gr }, { t: 'Incendios y focos', color: COL.bad, g: gi, n: I.incendios.length }, { t: 'Indicios medioambientales', color: COL.violet, g: ga, n: I.ambiente.length, off: true }], m);
    leyenda('<b style="color:#e8ebf3">Riesgo</b><div class="esc" style="background:linear-gradient(90deg,#34d399,#f87171)"></div><div class="rng"><span>bajo</span><span>extremo</span></div><span style="color:#fef08a">●</span> foco > 600 °C · <span style="color:#fb923c">●</span> foco');
    tabla('inc', [['Incendio', x => '<b>' + esc(x.n) + '</b>'], ['Estado', x => pill(x.estado, x.estado === 'Activo' ? 'bad' : x.estado === 'Extinguido' ? 'ok' : 'warn')], ['Ha', x => n(x.ha)], ['Viento', x => x.viento + ' ' + x.dir], ['Medios', x => x.medios]], I.incendios);
    chartBase();
    const por = {}; I.ambiente.forEach(a => por[a.tipo] = (por[a.tipo] || 0) + 1);
    chart('c1', { type: 'doughnut', data: { labels: Object.keys(por), datasets: [{ data: Object.values(por), backgroundColor: Object.keys(por).map(k => TA[k]), borderColor: '#0d1322' }] }, options: { plugins: leg } });
    chart('c2', { type: 'bar', data: { labels: I.ha_anual.map(x => x.anio), datasets: [{ label: 'Hectáreas quemadas', data: I.ha_anual.map(x => x.ha), backgroundColor: COL.orange }] }, options: { plugins: noleg } });
    const top = I.riesgo.slice().sort((a, b) => b.idx - a.idx).slice(0, 10);
    chart('c3', { type: 'bar', data: { labels: top.map(x => x.prov), datasets: [{ data: top.map(x => x.idx), backgroundColor: top.map(x => mezcla('#34d399', '#f87171', x.idx / 100)) }] }, options: { indexAxis: 'y', plugins: noleg } });
  }

  /* ================= Infraestructuras críticas ================= */
  function infra(d) {
    const A = d[0].activos, SV = { OK: COL.ok, Leve: COL.amber, Moderada: COL.orange, Crítica: COL.bad };
    kpis([{ e: 'Activos inspeccionados', v: A.length, n: '7 tipos de infraestructura' }, { e: 'Hallazgos críticos', v: A.filter(x => x.sev === 'Crítica').length, n: 'requieren actuación inmediata' }, { e: 'Hallazgos moderados', v: A.filter(x => x.sev === 'Moderada').length, n: 'programar reparación' },
      { e: 'Sin incidencias', v: A.filter(x => x.sev === 'OK').length, n: 'de ' + A.length }, { e: 'Imágenes analizadas', v: n(sum(A, x => x.img)), n: 'por modelo de visión' }]);
    const m = mapa('mapa'), gp = L.layerGroup().addTo(m), tipos = Array.from(new Set(A.map(x => x.tipo)));
    function pinta(t) { gp.clearLayers(); A.filter(x => t === 'Todos' || x.tipo === t).forEach(x => dot(x.lat, x.lon, SV[x.sev], x.sev === 'Crítica' ? 8 : 6, '<b>' + esc(x.activo) + '</b><br>' + esc(x.hallazgo) + '<br>' + x.sev).on('click', () => fi(x)).addTo(gp)); }
    tabs('capas', ['Todos'].concat(tipos).map(t => [t, t.split(' ')[0] === 'Línea' ? 'Líneas AT' : t.split(' / ')[0]]), pinta);
    leyenda('<b style="color:#e8ebf3">Severidad</b>' + Object.keys(SV).map(k => '<br><span style="color:' + SV[k] + '">●</span> ' + k).join(''));
    function fi(x) { ficha('<h3>' + esc(x.activo) + '</h3><p class="sub">' + esc(x.tipo) + '</p>' + dl([['Hallazgo', esc(x.hallazgo)], ['Severidad', pill(x.sev, x.sev === 'Crítica' ? 'bad' : x.sev === 'OK' ? 'ok' : 'warn')], ['Método', esc(x.metodo)], ['Última inspección', 'hace ' + x.insp_dias + ' días'], ['Imágenes procesadas', n(x.img)]])); }
    fi(A.filter(x => x.sev === 'Crítica')[0]);
    chartBase();
    const sv = ['Crítica', 'Moderada', 'Leve', 'OK'];
    chart('c1', { type: 'bar', data: { labels: tipos.map(t => t.split(' / ')[0]), datasets: sv.map(s => ({ label: s, data: tipos.map(t => A.filter(x => x.tipo === t && x.sev === s).length), backgroundColor: SV[s] })) }, options: { indexAxis: 'y', plugins: leg, scales: { x: { stacked: true }, y: { stacked: true } } } });
    tabla('tabla', [['Activo', x => '<b>' + esc(x.activo) + '</b>'], ['Tipo', x => esc(x.tipo)], ['Hallazgo', x => esc(x.hallazgo)], ['Severidad', x => pill(x.sev, x.sev === 'Crítica' ? 'bad' : 'warn')], ['Última inspección', x => x.insp_dias + ' d']],
      A.filter(x => x.sev === 'Crítica' || x.sev === 'Moderada').sort((a, b) => (a.sev === 'Crítica' ? 0 : 1) - (b.sev === 'Crítica' ? 0 : 1)).slice(0, 30));
  }

  /* ================= Movilidad y trenes ================= */
  function movilidad(d) {
    const M = d[0], T = M.trenes;
    kpis([{ e: 'Trenes en circulación', v: T.length, n: 'posición GTFS-RT (simulada)' }, { e: 'Con retraso > 5 min', v: T.filter(x => x.retraso_min > 5).length, n: 'sobre ' + T.length }, { e: 'Incidencias en vía', v: T.filter(x => x.incidencia).length, n: 'catenaria, obras, intrusión' },
      { e: 'Velocidad media AVE', v: n(sum(T.filter(x => x.tipo === 'AVE'), x => x.vel) / T.filter(x => x.tipo === 'AVE').length) + ' km/h', n: 'sobre trenes AVE' }, { e: 'Retenciones graves', v: M.trafico.filter(x => x.km_retencion > 8).length, n: '> 8 km · DGT (simulado)' }]);
    const m = mapa('mapa', { c: [40.0, -3.2], z: 5.75 }), CT = { AVE: COL.bad, Alvia: COL.amber, Intercity: COL.violet, Euromed: COL.orange, 'Cercanías': COL.blue };
    const gl = L.layerGroup(M.lineas.map(l => L.polyline(l.pts, { color: CT[l.tipo], weight: 1.4, opacity: .5, dashArray: l.tipo === 'Cercanías' ? '3 4' : null }))).addTo(m);
    const mk = T.map(t => { const k = icono(t.lat, t.lon, CT[t.tipo], 'ci', ''); tip(k, ''); k._t = t; return k; });
    const gt = L.layerGroup(mk).addTo(m);
    const gtr = L.layerGroup(M.trafico.map(x => dot(x.lat, x.lon, COL.bad, 4 + x.km_retencion * .8, '<b>' + esc(x.lugar) + '</b><br>' + x.km_retencion + ' km de retención · ' + x.causa, { fillOpacity: .45, weight: 1, color: '#f87171' })));
    chips('chips', [{ t: 'Líneas', color: '#8e9ab3', g: gl }, { t: 'Trenes', color: COL.bad, g: gt, n: T.length }, { t: 'Retenciones de tráfico', color: '#f87171', g: gtr, n: M.trafico.length }], m);
    leyenda('<b style="color:#e8ebf3">Tipo de tren</b>' + Object.keys(CT).map(k => '<br><span style="color:' + CT[k] + '">●</span> ' + k).join(''));
    const L_ = M.lineas;
    function pos(t) { const pts = L_[t.lineaid].pts, seg = pts.slice(1).map((p, i) => Math.hypot(p[0] - pts[i][0], p[1] - pts[i][1])), tot = sum(seg); let dd = t.t * tot;
      for (let i = 0; i < seg.length; i++) { if (dd <= seg[i]) { const f = dd / seg[i]; return [pts[i][0] + (pts[i + 1][0] - pts[i][0]) * f, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * f]; } dd -= seg[i]; } return pts[pts.length - 1]; }
    function pintaTabla() {
      tabla('trenes', [['Tren', x => '<b>' + x.id + '</b>'], ['Línea', x => esc(x.linea)], ['Sentido', x => esc(x.sentido > 0 ? x.origen + ' → ' + x.destino : x.destino + ' → ' + x.origen)], ['Vel.', x => Math.round(x.vel) + ' km/h'],
        ['Retraso', x => x.retraso_min ? pill(x.retraso_min + ' min', x.retraso_min > 9 ? 'bad' : 'warn') : pill('puntual', 'ok')], ['Ocupación', x => barra(x.ocupacion, 100) + ' %'], ['Incidencia', x => esc(x.incidencia || '–')]], T.slice().sort((a, b) => b.retraso_min - a.retraso_min));
    }
    function mueve() {
      T.forEach((t, i) => { const pp = L_[t.lineaid].pts, len = sum(pp.slice(1).map((p, j) => km(pp[j][0], pp[j][1], p[0], p[1]))) || 400; t.t += t.sentido * (t.vel / 30) / len; if (t.t > 1) { t.t = 1; t.sentido = -1; } if (t.t < 0) { t.t = 0; t.sentido = 1; }
        const p = pos(t); mk[i].setLatLng(p); mk[i].setTooltipContent('<b>' + t.id + '</b> · ' + esc(t.linea) + '<br>' + Math.round(t.vel) + ' km/h · ' + (t.retraso_min ? t.retraso_min + ' min de retraso' : 'puntual') + (t.incidencia ? '<br>⚠ ' + esc(t.incidencia) : '')); });
    }
    T.forEach((t, i) => mk[i].setTooltipContent('<b>' + t.id + '</b> · ' + esc(t.linea) + '<br>' + Math.round(t.vel) + ' km/h · ' + (t.retraso_min ? t.retraso_min + ' min de retraso' : 'puntual') + (t.incidencia ? '<br>⚠ ' + esc(t.incidencia) : '')));
    if (!matchMedia('(prefers-reduced-motion: reduce)').matches) setInterval(mueve, 2000);
    pintaTabla();
    tabla('ret', [['Tramo', x => esc(x.lugar)], ['Retención', x => n(x.km_retencion, 1) + ' km'], ['Causa', x => esc(x.causa)]], M.trafico.slice().sort((a, b) => b.km_retencion - a.km_retencion).slice(0, 8));
    chartBase();
    chart('c1', { type: 'bar', data: { labels: M.puntualidad.map(x => x.tipo), datasets: [{ label: '% puntualidad', data: M.puntualidad.map(x => x.pct), backgroundColor: M.puntualidad.map(x => CT[x.tipo]) }] }, options: { plugins: noleg, scales: { y: { min: 70, max: 100 } } } });
  }

  /* ================= Eventos y multitudes ================= */
  function eventos(d) {
    const E = d[0], ev = E.eventos;
    kpis([{ e: 'Eventos monitorizados', v: ev.length, n: 'ahora mismo · muestra' }, { e: 'Asistentes estimados', v: n(sum(ev, x => x.estimado)), n: 'conteo por visión aérea' }, { e: 'Por encima del aforo', v: ev.filter(x => x.estimado > x.aforo).length, n: 'riesgo alto' },
      { e: 'Densidad máxima', v: n(Math.max.apply(null, ev.map(x => x.densidad)), 1) + ' pers./m²', n: 'umbral de riesgo: 4' }, { e: 'Drones desplegados', v: sum(ev, x => x.dron), n: 'vigilancia y perímetro' }]);
    const m = mapa('mapa', { c: [39.8, -3.0], z: 5.75 });
    const g = L.layerGroup(ev.map(x => dot(x.lat, x.lon, x.riesgo === 'Alto' ? COL.bad : x.riesgo === 'Medio' ? COL.amber : COL.ok, Math.sqrt(x.estimado / 1000) * 1.2 + 4, '<b>' + esc(x.n) + '</b><br>' + n(x.estimado) + ' personas (aforo ' + n(x.aforo) + ')<br>Densidad ' + x.densidad + ' pers./m²', { fillOpacity: .6 }))).addTo(m);
    chips('chips', [{ t: 'Eventos', color: COL.amber, g: g, n: ev.length }], m);
    leyenda('<b style="color:#e8ebf3">Riesgo</b><br><span style="color:#34d399">●</span> Bajo · <span style="color:#f5b942">●</span> Medio · <span style="color:#f87171">●</span> Alto<br>Tamaño = asistentes estimados');
    tabla('tabla', [['Evento', x => '<b>' + esc(x.n) + '</b>'], ['Tipo', x => esc(x.tipo)], ['Estimado', x => n(x.estimado)], ['Aforo', x => n(x.aforo)], ['Ocupación', x => barra(x.estimado / x.aforo * 100, 110, x.estimado > x.aforo ? COL.bad : COL.acc) + ' %'], ['Densidad', x => x.densidad + ' pers./m²'], ['Drones', x => x.dron], ['Riesgo', x => pill(x.riesgo, x.riesgo === 'Alto' ? 'bad' : x.riesgo === 'Medio' ? 'warn' : 'ok')]], ev.slice().sort((a, b) => b.estimado / b.aforo - a.estimado / a.aforo));
    chartBase();
    chart('c1', { type: 'line', data: { labels: E.flujo.map(x => x.h), datasets: [{ label: 'Personas por minuto (entrada)', data: E.flujo.map(x => x.v), borderColor: COL.acc, backgroundColor: 'rgba(129,140,248,.15)', fill: true, tension: .35, pointRadius: 0 }] }, options: { plugins: noleg } });
  }

  /* ================= Seguimiento de incendios ================= */
  const RUMBOS = ['norte', 'noreste', 'este', 'sureste', 'sur', 'suroeste', 'oeste', 'noroeste'];
  function seguimiento(d) {
    const S = d[0].incendios;
    const m = mapa('mapa', { c: [40, -4], z: 6 });
    const G = {}; ['per', 'prev', 'cal', 'pob', 'dr', 'fr'].forEach(k => G[k] = L.layerGroup());
    chips('chips', [{ t: 'Perímetros', color: COL.orange, g: G.per }, { t: 'Previsión', color: '#ffffff', g: G.prev }, { t: 'Puntos calientes', color: '#fde047', g: G.cal }, { t: 'Frentes', color: COL.bad, g: G.fr },
      { t: 'Poblaciones', color: COL.blue, g: G.pob }, { t: 'Drones', color: COL.acc, g: G.dr }], m);
    const EP = { Evacuada: COL.bad, Confinamiento: COL.amber, 'En vigilancia': COL.blue, 'Sin riesgo': COL.ok };
    let I = S[0];
    function pinta(idx) {
      const p = I.perimetros, u = p[idx];
      Object.keys(G).forEach(k => G[k].clearLayers());
      p.slice(0, idx + 1).forEach((q, i) => tip(L.polygon(q.pts, { color: mezcla('#fb923c', '#ef4444', i / 4), weight: i === idx ? 2.5 : 1, fillColor: mezcla('#fb923c', '#ef4444', i / 4), fillOpacity: .08 + i * .05 }), 'T+' + q.h + ' h · ' + n(q.ha, 1) + ' ha · perímetro ' + n(q.km, 1) + ' km').addTo(G.per));
      icono(I.lat, I.lon, '#fde047', 'ci', '<b>Punto de inicio</b><br>' + esc(I.causa)).addTo(G.per);
      tip(L.polygon(I.prevision.pts, { color: '#fff', weight: 1.5, dashArray: '6 5', fill: false }), 'Previsión a +6 h: ' + n(I.prevision.ha) + ' ha (modelo de propagación)').addTo(G.prev);
      I.calientes.forEach(h => dot(h.lat, h.lon, h.k > 700 ? '#fde047' : COL.orange, 3, h.k + ' K · ' + esc(h.fuente), { fillOpacity: .9, weight: 0 }).addTo(G.cal));
      I.frentes.forEach(f => icono(f.lat, f.lon, f.estado === 'Activo' ? COL.bad : COL.ok, 'di', '<b>' + esc(f.n) + '</b><br>Velocidad ' + f.ros + ' m/min · llama ' + f.llama + ' m<br>' + f.estado, f.estado === 'Activo').addTo(G.fr));
      I.poblaciones.forEach(q => icono(q.lat, q.lon, EP[q.estado], 'sq', '<b>' + esc(q.n) + '</b><br>' + n(q.hab) + ' hab. · ' + q.km + ' km<br>' + q.estado + (q.llegada_h !== null ? '<br>Llegada estimada en ' + q.llegada_h + ' h' : '')).addTo(G.pob));
      I.drones.forEach(q => icono(q.lat, q.lon, COL.acc, 'tr', '<b>' + q.id + '</b> · ' + esc(q.tarea) + '<br>Batería ' + q.bateria + ' %').addTo(G.dr));
      $('#horat').textContent = 'T+' + u.h + ' h · ' + n(u.ha, 1) + ' ha';
      return u;
    }
    function selecciona(id) {
      I = S.find(x => x.id === id);
      const sl = $('#hora'); sl.max = I.perimetros.length - 1; sl.value = sl.max;
      const u = pinta(+sl.value), ac = I.estado === 'Activo';
      m.fitBounds(L.polygon(I.prevision.pts).getBounds().pad(.6));
      const medios = sum(I.medios.slice(0, 5), x => x[1]), amen = sum(I.poblaciones.filter(q => q.estado === 'Evacuada' || q.estado === 'Confinamiento'), q => q.hab);
      kpis([{ e: 'Superficie quemada', v: n(u.ha, 1) + ' ha', n: 'previsión +6 h: ' + n(I.prevision.ha) + ' ha' }, { e: 'Perímetro', v: n(u.km, 1) + ' km', n: 'medido con drones' }, { e: 'Propagación máx.', v: n(Math.max.apply(null, I.frentes.map(f => f.ros))) + ' m/min', n: 'frente de cabeza' },
        { e: 'Contención', v: I.serie[I.serie.length - 1].cont + ' %', n: ac ? 'del perímetro' : 'incendio controlado' }, { e: 'Medios desplegados', v: medios + I.drones.length, n: I.drones.length + ' drones Argos' }, { e: 'Población afectada', v: n(amen), n: 'evacuada o confinada' }]);
      ficha('<h3>' + esc(I.n) + '</h3><p class="sub">' + I.id + '</p>' + dl([['Estado', pill(I.estado, ac ? 'bad' : 'ok')], ['Nivel de emergencia', I.nivel], ['Causa probable', esc(I.causa)], ['Duración', I.dur_h + ' h'],
        ['Viento', 'del ' + RUMBOS[Math.round(I.viento_de / 45) % 8] + ' · ' + I.viento_kmh + ' km/h'], ['Humedad / temperatura', I.humedad + ' % · ' + I.temp + ' °C']]));
      chartBase();
      const lb = I.serie.map(x => 'T+' + x.h + ' h').concat(['+6 h (prev.)']);
      chart('c1', { data: { labels: lb, datasets: [{ type: 'line', label: 'Superficie (ha)', data: I.serie.map(x => x.ha).concat([null]), borderColor: COL.orange, backgroundColor: 'rgba(251,146,60,.18)', fill: true, tension: .3, yAxisID: 'y' },
        { type: 'line', label: 'Previsión', data: I.serie.map((x, i) => i === I.serie.length - 1 ? x.ha : null).concat([I.prevision.ha]), borderColor: '#fff', borderDash: [5, 4], pointRadius: 3, yAxisID: 'y' },
        { type: 'bar', label: 'Contención (%)', data: I.serie.map(x => x.cont).concat([null]), backgroundColor: 'rgba(52,211,153,.4)', yAxisID: 'y1' }] },
        options: { plugins: leg, scales: { y: { position: 'left', title: { display: true, text: 'ha' } }, y1: { position: 'right', min: 0, max: 100, grid: { drawOnChartArea: false }, title: { display: true, text: '% contención' } } } } });
      chart('c2', { type: 'bar', data: { labels: I.serie.map(x => 'T+' + x.h + ' h'), datasets: [{ label: 'Velocidad de propagación (m/min)', data: I.serie.map(x => x.ros), backgroundColor: COL.bad }] }, options: { plugins: noleg } });
      tabla('frentes', [['Frente', x => esc(x.n)], ['Velocidad', x => x.ros + ' m/min'], ['Llama', x => x.llama + ' m'], ['Estado', x => pill(x.estado, x.estado === 'Activo' ? 'bad' : x.estado === 'Controlado' ? 'ok' : 'warn')]], I.frentes);
      tabla('pobl', [['Población', x => esc(x.n)], ['Habitantes', x => n(x.hab)], ['Distancia', x => x.km + ' km'], ['Llegada', x => x.llegada_h !== null ? 'en ' + x.llegada_h + ' h' : '–'], ['Estado', x => pill(x.estado, x.estado === 'Evacuada' ? 'bad' : x.estado === 'Confinamiento' ? 'warn' : x.estado === 'Sin riesgo' ? 'ok' : '')]], I.poblaciones);
      tabla('medios', [['Medio', x => esc(x[0])], ['Desplegados', x => x[1]]], I.medios);
      $('#tl').innerHTML = I.eventos.map(e => '<li><span class="hora" style="width:auto">' + esc(e[0]) + '</span><span>' + esc(e[1]) + '</span><i class="pt"></i></li>').join('');
    }
    $('#hora').oninput = e => pinta(+e.target.value);
    tabs('capas', S.map(x => [x.id, x.n.split(' (')[0]]), selecciona);
  }

  /* ================= Fauna protegida ================= */
  function fauna(d) {
    const F = d[0], E = {}; F.especies.forEach(e => E[e.id] = e);
    const m = mapa('mapa', { c: [40.6, -4.6], z: 5.75 });
    const G = {}; ['zo', 'av', 'co', 're', 'am'].forEach(k => G[k] = L.layerGroup());
    let sp = 'todas';
    chips('chips', [{ t: 'Territorio', color: '#8e9ab3', g: G.zo }, { t: 'Avistamientos', color: COL.acc, g: G.av }, { t: 'Collares GPS', color: COL.ok, g: G.co }, { t: 'Nidos y madrigueras (exclusión de vuelo)', color: COL.amber, g: G.re }, { t: 'Amenazas', color: COL.bad, g: G.am }], m);
    const nocturna = s => s === 'lince' || s === 'lobo' || s === 'oso';
    function act24(i) { let h = 0; for (const c of i.id) h = (h * 31 + c.charCodeAt(0)) % 997; return Array.from({ length: 24 }, (_, k) => Math.max(2, Math.round(i.actividad * (nocturna(i.sp) ? .55 + .45 * Math.cos((k - 1) / 24 * 2 * Math.PI) : .55 + .45 * Math.cos((k - 13) / 24 * 2 * Math.PI)) + ((h * (k + 3)) % 17) - 8))); }
    function fi(i) {
      const e = E[i.sp];
      ficha('<h3>' + esc(i.id) + ' · ' + esc(e.n) + '</h3><p class="sub">' + esc(i.zona) + '</p>' + dl([['Sexo / edad', (i.sexo === 'M' ? 'Macho' : 'Hembra') + ' · ' + i.edad + ' años'], ['Estado del collar', pill(i.estado, i.estado === 'Normal' ? 'ok' : i.estado.indexOf('Inmóvil') === 0 ? 'bad' : 'warn')],
        ['Batería del collar', i.bateria + ' %'], ['Recorrido diario', i.km_dia + ' km'], ['Actividad', i.actividad + ' %'], ['Última posición', n(i.lat, 4) + ', ' + n(i.lon, 4)]]));
      chart('c3', { type: 'line', data: { labels: Array.from({ length: 24 }, (_, k) => k + 'h'), datasets: [{ data: act24(i), borderColor: e.color, backgroundColor: e.color + '33', fill: true, tension: .35, pointRadius: 0 }] }, options: { plugins: noleg, scales: { y: { min: 0, max: 100, title: { display: true, text: 'actividad %' } } } } });
    }
    function pinta(s) {
      sp = s; Object.keys(G).forEach(k => G[k].clearLayers());
      const f = x => sp === 'todas' || x.sp === sp, ind = F.individuos.filter(f), av = F.avistamientos.filter(f), re = F.refugios.filter(f), am = F.amenazas.filter(f), zo = F.zonas.filter(f), es = F.especies.filter(x => sp === 'todas' || x.id === sp);
      zo.forEach(z => tip(L.circle([z.lat, z.lon], { radius: z.r_km * 1000, color: E[z.sp].color, weight: 1, fillColor: E[z.sp].color, fillOpacity: .09, dashArray: '4 4' }), '<b>' + esc(E[z.sp].n) + '</b><br>' + esc(z.n)).addTo(G.zo));
      av.forEach(a => dot(a.lat, a.lon, E[a.sp].color, 4, '<b>' + esc(E[a.sp].n) + '</b> · ' + a.n + ' ejemplar' + (a.n > 1 ? 'es' : '') + '<br>' + esc(a.fuente) + ' · hace ' + a.dia + ' d', { fillOpacity: .85 }).addTo(G.av));
      ind.forEach(i => {
        L.polyline(i.track, { color: E[i.sp].color, weight: 1.4, opacity: .7 }).addTo(G.co);
        icono(i.lat, i.lon, i.estado === 'Normal' ? E[i.sp].color : COL.bad, 'ci', '<b>' + i.id + '</b> · ' + esc(E[i.sp].n) + '<br>' + i.estado, i.estado !== 'Normal').on('click', () => fi(i)).addTo(G.co);
      });
      re.forEach(r => {
        L.circle([r.lat, r.lon], { radius: r.excl_m, color: COL.amber, weight: 1, fillColor: COL.amber, fillOpacity: .25 }).addTo(G.re);
        icono(r.lat, r.lon, E[r.sp].color, 'di', '<b>' + esc(r.tipo) + ' de ' + esc(E[r.sp].n.toLowerCase()) + '</b><br>' + (r.activo ? 'Activo' : 'Inactivo') + ' · exclusión de vuelo ' + r.excl_m + ' m<br>Seguimiento: ' + esc(r.seguimiento)).addTo(G.re);
      });
      am.forEach(a => icono(a.lat, a.lon, COL.bad, 'sq', '<b>' + esc(a.tipo) + '</b> · ' + esc(E[a.sp].n) + '<br>hace ' + a.dia + ' d · ' + a.estado).addTo(G.am));
      if (sp === 'todas') m.setView([40.6, -4.6], 5.75); else m.fitBounds(L.latLngBounds(zo.map(z => [z.lat, z.lon])).pad(.5));
      const pob = sum(es, e => e.poblacion), tend = sum(es, e => e.tendencia * e.poblacion) / pob;
      const alert = ind.filter(i => i.estado !== 'Normal').length;
      kpis([{ e: sp === 'todas' ? 'Especies seguidas' : 'Estado de conservación', v: sp === 'todas' ? es.length : E[sp].estado, n: sp === 'todas' ? 'amenazadas o protegidas' : E[sp].cientifico }, { e: 'Población estimada', v: n(pob), n: 'individuos · muestra' },
        { e: 'Tendencia anual', v: (tend > 0 ? '+' : '') + n(tend, 1) + ' %', n: 'media ponderada' }, { e: 'Collares GPS', v: ind.length, n: alert + ' con alerta' }, { e: 'Avistamientos (30 d)', v: av.length, n: av.filter(a => a.fuente === 'Dron térmico').length + ' por dron térmico' },
        { e: 'Amenazas sin verificar', v: am.filter(a => a.estado === 'Nueva').length, n: 'veneno, lazos, atropellos…' }, { e: 'Nidos y madrigueras activos', v: re.filter(r => r.activo).length, n: 'con exclusión de vuelo' }]);
      leyenda('<b style="color:#e8ebf3">Especies</b>' + F.especies.map(e => '<br><span style="color:' + e.color + '">●</span> ' + esc(e.n)).join('') + '<br><span style="color:#f5b942">◆</span> Nido o madriguera · <span style="color:#f87171">■</span> Amenaza');
      chartBase();
      if (sp === 'todas') chart('c1', { type: 'line', data: { labels: F.especies[0].serie.map(x => x.anio), datasets: F.especies.map(e => ({ label: e.n, data: e.serie.map(x => Math.round(x.n / e.serie[0].n * 100)), borderColor: e.color, backgroundColor: e.color, pointRadius: 0, tension: .3 })) }, options: { plugins: leg, scales: { y: { title: { display: true, text: 'índice (2015 = 100)' } } }, interaction: { mode: 'index', intersect: false } } });
      else chart('c1', { type: 'line', data: { labels: E[sp].serie.map(x => x.anio), datasets: [{ label: E[sp].n, data: E[sp].serie.map(x => x.n), borderColor: E[sp].color, backgroundColor: E[sp].color + '33', fill: true, tension: .3 }] }, options: { plugins: noleg, scales: { y: { title: { display: true, text: 'individuos' } } } } });
      const tp = {}; am.forEach(a => tp[a.tipo] = (tp[a.tipo] || 0) + 1);
      const tk = Object.keys(tp).sort((a, b) => tp[b] - tp[a]);
      chart('c2', { type: 'bar', data: { labels: tk, datasets: [{ data: tk.map(k => tp[k]), backgroundColor: COL.bad }] }, options: { indexAxis: 'y', plugins: noleg } });
      const fil = ind.filter(i => i.estado !== 'Normal').map(i => ({ k: 'Collar', e: E[i.sp].n, d: i.id + ' · ' + i.estado, z: i.zona, s: i.estado.indexOf('Inmóvil') === 0 ? 'Crítica' : 'Revisar' }))
        .concat(am.filter(a => a.estado === 'Nueva').map(a => ({ k: 'Amenaza', e: E[a.sp].n, d: a.tipo, z: n(a.lat, 3) + ', ' + n(a.lon, 3), s: 'Revisar' })));
      tabla('tabla', [['Origen', x => esc(x.k)], ['Especie', x => esc(x.e)], ['Detalle', x => esc(x.d)], ['Zona / posición', x => esc(x.z)], ['Prioridad', x => pill(x.s, x.s === 'Crítica' ? 'bad' : 'warn')]], fil.sort((a, b) => (a.s === 'Crítica' ? 0 : 1) - (b.s === 'Crítica' ? 0 : 1)));
      fi(ind.filter(i => i.estado !== 'Normal')[0] || ind[0]);
    }
    tabs('capas', [['todas', 'Todas']].concat(F.especies.map(e => [e.id, e.n.split(' ')[0] === 'Águila' ? 'Águila imp.' : e.n.split(' ')[0]])), pinta);
  }

  /* ---------- arranque ---------- */
  const page = document.body.getAttribute('data-page'), U = '/argos/data/';
  const CARGAS = { centro: ['flota', 'desaparecidos', 'incendios', 'infra', 'vespa'], recursos: ['recursos'], flota: ['flota'], desaparecidos: ['desaparecidos'], agro: ['agro'], vespa: ['vespa'], incendios: ['incendios'], infra: ['infra'], movilidad: ['movilidad'], eventos: ['eventos'], seguimiento: ['seguimiento_incendios'], fauna: ['fauna'] };
  const FN = { centro, recursos, flota, desaparecidos, agro, vespa, incendios, infra, movilidad, eventos, seguimiento, fauna };
  if (CARGAS[page]) {
    Promise.all([get('/brujula/data/maquetas/espana.geojson')].concat(CARGAS[page].map(k => get(U + k + '.json')))).then(r => { GEO = r[0]; FN[page](r.slice(1)); })
      .catch(e => { const m = $('#err'); if (m) { m.hidden = false; m.textContent = 'No se pudieron cargar los datos: ' + e.message; } console.error(e); });
  }
})();
