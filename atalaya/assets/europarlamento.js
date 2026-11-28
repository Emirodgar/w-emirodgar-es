/* Parlamento Europeo de Atalaya: hemiciclo de eurodiputados, voto por provincia en las europeas, histórico y altas/bajas entre legislaturas.
   Datos: /atalaya/data/parlamento/europarlamento.json (lo genera scripts/atalaya/build_europarlamento.py; nunca se borra nada). */
(function () {
  'use strict';
  var $ = function (id) { return document.getElementById(id); };
  var esc = function (s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };
  var norm = function (s) { return String(s || '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase(); };
  var fdate = function (d) { return d ? d.split('-').reverse().join('/') : '—'; };
  var initials = function (n) { return (n || '?').split(' ').filter(function (w) { return /^[A-ZÁÉÍÓÚÑ]/.test(w); }).slice(0, 2).map(function (w) { return w[0]; }).join(''); };
  var fnum = function (n) { return Number(n).toLocaleString('es-ES'); };

  /* partido nacional (nombre del Parlamento Europeo, sigla o nombre de Interior) -> clave */
  var PAL = { PP: ['PP', '#3b9cff'], PSOE: ['PSOE', '#ef4444'], VOX: ['Vox', '#7ac943'], SUMAR: ['Sumar / IU / Verdes', '#d6246e'], PODEMOS: ['Podemos', '#9b59d0'], ERC: ['ERC', '#f95838'], JUNTS: ['Junts / CiU', '#00c3b2'],
    BILDU: ['EH Bildu', '#03cfb5'], PNV: ['PNV', '#046e44'], BNG: ['BNG', '#76b2e1'], CC: ['CC', '#ffd74f'], CS: ['Cs', '#fb923c'], UCD: ['UCD', '#16a34a'], AP: ['AP / PP', '#60a5fa'], SALF: ['SALF', '#e11d48'],
    COMPROMIS: ['Compromís', '#f59e0b'], OTROS: ['Otros', '#94a3b8'] };
  function pk(txt) {
    var t = norm(txt);
    if (!t) return 'OTROS';
    if (/popular|^pp\b|\bpp$|alianza popular|^pp-|^pp\s|\bpp-|union del pueblo|\bupn\b|foro|\bfac\b/.test(t)) return 'PP';
    if (/^cp$|^ap$/.test(t)) return 'AP';
    if (/socialista|psoe|psc|pse-|\bpsoe/.test(t)) return 'PSOE';
    if (/\bvox\b/.test(t)) return 'VOX';
    if (/compromis|coalicio compromis/.test(t)) return 'COMPROMIS';
    if (/sumar|izquierda unida|\biu\b|comuns|ezker|verdes|\bequo\b|mas pais|más pais|primavera europea|plataforma|iniciativa|\bicv\b|ipcv|\bpce\b|\beuia\b|catalunya en comu|unidas/.test(t)) return 'SUMAR';
    if (/podemos|ahora republicas/.test(t)) return t.indexOf('republicas') >= 0 ? 'ERC' : 'PODEMOS';
    if (/erc|esquerra/.test(t)) return 'ERC';
    if (/junts|jxcat|\bciu\b|convergencia|democratica|\bcdc\b|pdecat|^udc$|puede|coalicion por europa|coalicion per europa|lliures/.test(t)) return 'JUNTS';
    if (/bildu|eusko alkartasuna|\bea\b|herri batasuna|\bhb\b|ceus|aralar/.test(t)) return 'BILDU';
    if (/pnv|bnv|eaj|nacionalista vasco/.test(t)) return 'PNV';
    if (/bng|bloque nacionalista/.test(t)) return 'BNG';
    if (/coalicion canaria|^cc\b|\bcc-|\bcca\b|^cn\b/.test(t)) return 'CC';
    if (/ciudadanos|^cs\b|\bcs\b|c's/.test(t)) return 'CS';
    if (/\bucd\b|centro democratico/.test(t)) return 'UCD';
    if (/salf|acabo la fiesta/.test(t)) return 'SALF';
    return 'OTROS';
  }
  var col = function (k) { return (PAL[k] || PAL.OTROS)[1]; }, nm = function (k) { return (PAL[k] || PAL.OTROS)[0]; };

  /* grupos del Parlamento Europeo, de izquierda a derecha en el hemiciclo */
  var GORD = [/left|gue|ngl/i, /verts|verdes|greens/i, /s&d|^s-d|pse|socialist/i, /renew|alde|ldr|liberal/i, /ppe|epp|^pe$/i, /ecr|cre/i, /pfe|patriots|^id$|ni$|esn|ind|upe|eld|edd|ueo|rde|^fe$/i];
  function gorden(g) { for (var i = 0; i < GORD.length; i++) if (GORD[i].test(g || '')) return i; return GORD.length; }

  var D, GJ, map, byP = {}, cur, vig = [], fG = '', fK = '', fQ = '', showOff = false, SL = {}, chart, chartV, layer, CEN = {}, PN = {};

  Promise.all([
    fetch('../data/parlamento/europarlamento.json').then(function (r) { return r.json(); }),
    fetch('../data/provincias.geojson').then(function (r) { return r.json(); }),
    fetch('../data/parlamento/europarlamento_fichas.json').then(function (r) { return r.ok ? r.json() : {}; }).catch(function () { return {}; })
  ]).then(function (a) { D = a[0]; GJ = a[1]; SL = a[2] || {}; init(); }).catch(function (e) { $('main').innerHTML = '<p class="empty">No se pudieron cargar los datos (' + esc(e && e.message) + ').</p>'; });

  var ROM = { 2: 'II', 3: 'III', 4: 'IV', 5: 'V', 6: 'VI', 7: 'VII', 8: 'VIII', 9: 'IX', 10: 'X' };
  function legName(n) { var l = D.legislaturas[n]; return l ? l.nombre : n; }
  function init() {
    cur = D.legislatura_actual;
    D.mandatos.forEach(function (m) { (byP[m.p] = byP[m.p] || []).push(m); m.k = pk(m.pt); });
    GJ.features.forEach(function (f) { PN[f.properties.c] = f.properties.n; });
    vig = D.mandatos.filter(function (m) { return m.l === cur; });
    $('capt').textContent = 'Datos oficiales del Parlamento Europeo capturados el ' + fdate(D.capturado);
    tabs(); renderAll(); fillSel(); $('dx').onclick = closeP; $('d2x').onclick = closeP2;
    document.addEventListener('keydown', function (e) { if (e.key !== 'Escape') return; if (!$('dr2').hidden) closeP2(); else if (!$('dr').hidden) closeP(); });
    $('q').oninput = function () { fQ = this.value; renderAll(); };
    $('fg').onchange = function () { fG = this.value; renderAll(); };
    $('off').onchange = function () { showOff = this.checked; renderAll(); };
  }
  function tabs() {
    var bs = document.querySelectorAll('.tabs button');
    bs.forEach(function (b) {
      b.onclick = function () {
        bs.forEach(function (x) { x.setAttribute('aria-selected', x === b); });
        $('tAct').hidden = b.dataset.t !== 'act'; $('tVot').hidden = b.dataset.t !== 'vot'; $('tHis').hidden = b.dataset.t !== 'his'; closeP();
        if (b.dataset.t === 'vot') initVotes(); if (b.dataset.t === 'his') drawHist();
      };
    });
  }
  function pool() { return vig.filter(function (m) { return showOff ? true : m.vig; }); }
  function pass(m) {
    if (fG && (m.g || '') !== fG) return false;
    if (fK && m.k !== fK) return false;
    if (fQ && norm(D.personas[m.p].n).indexOf(norm(fQ)) < 0) return false; return true;
  }

  /* ───── Eurodiputados ───── */
  function renderAll() {
    var P = pool(), cnt = {}; P.forEach(function (m) { cnt[m.k] = (cnt[m.k] || 0) + 1; });
    var ks = Object.keys(cnt).sort(function (a, b) { return cnt[b] - cnt[a]; });
    if (fK && !cnt[fK]) fK = '';
    $('kpis').innerHTML = '<button class="m" data-k="" aria-pressed="' + (fK === '') + '"><span>Total</span><b>' + P.length + '</b></button>' + ks.map(function (k) { return '<button class="m" style="--c:' + col(k) + '" data-k="' + k + '" aria-pressed="' + (fK === k) + '" title="Resaltar ' + esc(nm(k)) + ' en el hemiciclo"><span>' + esc(nm(k)) + '</span><b>' + cnt[k] + '</b></button>'; }).join('');
    $('kpis').querySelectorAll('button').forEach(function (b) { b.onclick = function () { fK = (b.dataset.k === fK) ? '' : b.dataset.k; renderAll(); }; });
    var gs = {}; P.forEach(function (m) { if (m.g) gs[m.g] = 1; });
    var gl = Object.keys(gs).sort(function (a, b) { return gorden(a) - gorden(b) || a.localeCompare(b); });
    $('fg').innerHTML = '<option value="">Todos los grupos</option>' + gl.map(function (g) { return '<option value="' + esc(g) + '"' + (fG === g ? ' selected' : '') + '>' + esc(g) + '</option>'; }).join('');
    var L2 = P.filter(pass).sort(function (a, b) { return D.personas[a.p].n.localeCompare(D.personas[b.p].n, 'es'); });
    $('cnt').textContent = L2.length + ' de ' + P.length;
    $('list').innerHTML = L2.length ? L2.map(function (m) { return '<button class="pr' + (m.vig ? '' : ' off') + '" data-p="' + esc(m.p) + '" style="--c:' + col(m.k) + '"><i></i><span><b>' + esc(D.personas[m.p].n) + '</b><small>' + esc(m.pt || 'Sin partido') + ' · ' + esc(m.g || '—') + (m.vig ? '' : ' · baja ' + fdate(m.baja || '')) + '</small></span></button>'; }).join('') : '<p class="empty">Nadie coincide con el filtro.</p>';
    $('list').querySelectorAll('button').forEach(function (b) { b.onclick = function () { openP(b.dataset.p); openP2(b.dataset.p); }; });
    $('lg').innerHTML = ks.map(function (k) { return '<span><i style="background:' + col(k) + '"></i>' + esc(nm(k)) + '</span>'; }).join('');
    hemi(P);
  }
  function hemi(P) { /* semicírculo: los escaños se ordenan por ángulo y se reparten por grupo europeo (izquierda→derecha), partido y nombre */
    var n = P.length, svg = $('hemi'), W = 700, H = 350, cx = W / 2, cy = H - 20, R0 = 125, R1 = 325;
    var filas = Math.max(2, Math.round(Math.sqrt(n / 6))), rs = [], tot = 0, i, j;
    for (i = 0; i < filas; i++) { var r = filas === 1 ? R1 : R0 + (R1 - R0) * i / (filas - 1); rs.push(r); tot += r; }
    var seats = [];
    var cuentas = rs.map(function (r) { return Math.floor(n * r / tot); }), s = cuentas.reduce(function (a, b) { return a + b; }, 0);
    for (i = 0; s < n; i = (i + 1) % filas) { cuentas[filas - 1 - i]++; s++; }
    rs.forEach(function (r, k) { for (j = 0; j < cuentas[k]; j++) { var a = Math.PI * (1 - (cuentas[k] === 1 ? .5 : j / (cuentas[k] - 1))); seats.push({ a: a, x: cx + r * Math.cos(a), y: cy - r * Math.sin(a) }); } });
    seats.sort(function (p, q) { return q.a - p.a; });
    var ord = P.filter(pass).concat(P.filter(function (m) { return !pass(m); })).sort(function (a, b) {
      return gorden(a.g) - gorden(b.g) || (a.g || '').localeCompare(b.g || '') || (a.k < b.k ? -1 : a.k > b.k ? 1 : D.personas[a.p].n.localeCompare(D.personas[b.p].n, 'es'));
    });
    var rad = Math.min(14, (R1 - R0) / filas * .42);
    svg.innerHTML = seats.map(function (st, q) {
      var m = ord[q]; if (!m) return '';
      var ok = pass(m);
      return '<circle class="seat" data-p="' + esc(m.p) + '" cx="' + st.x.toFixed(1) + '" cy="' + st.y.toFixed(1) + '" r="' + rad.toFixed(1) + '" fill="' + col(m.k) + '" fill-opacity="' + (ok ? (m.vig ? .95 : .35) : .1) + '" stroke="' + (ok && fK ? '#ffffff' : '#05070a') + '" stroke-width="1" style="cursor:pointer"><title>' + esc(D.personas[m.p].n) + ' · ' + esc(m.pt || '') + ' · ' + esc(m.g || '') + '</title></circle>';
    }).join('') + '<g pointer-events="none"><text x="' + cx + '" y="' + (cy - 30) + '" text-anchor="middle" fill="#e5e9f0" font-size="40" font-weight="700" font-family="JetBrains Mono,monospace">' + P.filter(pass).length + '</text><text x="' + cx + '" y="' + (cy - 8) + '" text-anchor="middle" fill="#8b97a8" font-size="12">' + (fK ? esc(nm(fK)) + ' · ' : '') + 'eurodiputados de España</text></g>';
    svg.querySelectorAll('.seat').forEach(function (c) { c.onclick = function () { var i = c.getAttribute('data-p'); openP(i); openP2(i); }; });
  }
  function openP(id) {
    var p = D.personas[id], ms = (byP[id] || []).slice().sort(function (a, b) { return b.l - a.l; }), m = ms[0], k = m ? m.k : 'OTROS';
    $('dFace').textContent = initials(p.n); $('dFace').style.setProperty('--c', col(k));
    $('dFace').setAttribute('role', 'button'); $('dFace').setAttribute('tabindex', '0'); $('dFace').setAttribute('aria-label', 'Abrir el segundo panel de ' + p.n);
    $('dFace').onclick = function () { openP2(id); }; $('dFace').onkeydown = function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); openP2(id); } };
    $('dName').innerHTML = '<button type="button" class="lk" title="Abrir el segundo panel">' + esc(p.n) + '</button>';
    $('dName').firstChild.onclick = function () { openP2(id); };
    $('dSub').textContent = (m && m.pt ? m.pt : 'Sin partido') + (m && m.g ? ' · ' + m.g : '');
    var rows = [];
    if (p.nac) rows.push(['Nacimiento', fdate(p.nac) + (p.lugar ? ' · ' + esc(p.lugar) : '')]);
    if (m) rows.push(['Estado', m.vig ? 'Eurodiputado/a en activo' : (m.l === cur ? 'Baja el ' + fdate(m.baja) : 'Fue eurodiputado/a')]);
    if (m && m.alta) rows.push(['Desde', fdate(m.alta)]);
    $('dBody').innerHTML = '<dl>' + rows.map(function (r) { return '<dt>' + r[0] + '</dt><dd>' + r[1] + '</dd>'; }).join('') + '</dl><h3>Legislaturas</h3><div class="chips">' +
      ms.map(function (x) { return '<span class="' + (x.l === cur ? 'cur' : '') + '" title="' + esc(x.pt || '') + (x.g ? ' · ' + esc(x.g) : '') + '">' + ROM[x.l] + ' · ' + esc(x.pt || '—') + '</span>'; }).join('') + '</div>' +
      '<p class="sub" style="margin-top:12px">Pulsa el nombre para abrir el segundo panel, con los mandatos y la foto.</p>';
    $('dFoot').innerHTML = 'Ficha oficial: <a href="https://www.europarl.europa.eu/meps/es/' + encodeURIComponent(id) + '" rel="nofollow noopener" target="_blank">Parlamento Europeo</a>';
    $('dr').hidden = false; $('dName').focus();
    if (!$('dr2').hidden) openP2(id);   /* con el segundo panel abierto, sigue a la persona elegida */
  }
  /* segundo panel, a la izquierda del primero y sin cerrarlo: mandatos, foto y enlace a la ficha completa */
  function openP2(id) {
    var p = D.personas[id], ms = (byP[id] || []).slice().sort(function (a, b) { return b.l - a.l; }), m = ms[0], k = m ? m.k : 'OTROS';
    var f = $('d2Face'); f.style.setProperty('--c', col(k)); f.textContent = initials(p.n);
    if (p.foto) { var im = new Image(); im.alt = ''; im.onload = function () { f.textContent = ''; f.appendChild(im); }; im.src = p.foto; }
    $('d2Name').textContent = p.n; $('d2Sub').textContent = (m && m.pt ? m.pt : 'Sin partido') + (m && m.g ? ' · ' + m.g : '');
    var filas = ms.map(function (x) { return '<tr><td>' + ROM[x.l] + '</td><td>' + esc(x.pt || '—') + '</td><td>' + esc(x.g || '—') + '</td><td>' + fdate(x.alta) + (x.baja ? ' → ' + fdate(x.baja) : '') + '</td></tr>'; }).join('');
    $('d2Body').innerHTML = '<h3>Mandatos</h3><table class="mt"><thead><tr><th>Leg.</th><th>Partido</th><th>Grupo</th><th>Periodo</th></tr></thead><tbody>' + filas + '</tbody></table>' +
      '<p class="sub" style="margin-top:10px">' + ms.length + (ms.length === 1 ? ' mandato' : ' mandatos') + ' desde ' + ROM[ms[ms.length - 1].l] + ' legislatura. Las altas y bajas son las registradas por el Parlamento Europeo.</p>';
    $('d2Foot').innerHTML = (SL[id] ? '<a href="/atalaya/fichas/eurodiputado/' + esc(SL[id]) + '/">Ficha completa</a> · ' : '') + '<a href="https://www.europarl.europa.eu/meps/es/' + encodeURIComponent(id) + '" rel="nofollow noopener" target="_blank">Parlamento Europeo</a>';
    $('dr2').hidden = false;
  }
  function closeP2() { $('dr2').hidden = true; if (!$('dr').hidden) { var b = $('dName').firstChild; if (b && b.focus) b.focus(); } }
  function closeP() { $('dr').hidden = true; $('dr2').hidden = true; }

  /* ───── Dónde se votó ───── */
  var vInit = false, vRes, vKeys;
  function ejecuta(eid) { return D.resultados && D.resultados[eid]; }
  function initVotes() {
    if (vInit) { map && map.invalidateSize(); return; }
    vInit = true;
    var es = Object.keys(D.resultados || {}).sort().reverse();
    if (!es.length) {
      $('vBody').innerHTML = '<p class="empty">Todavía no hay resultados electorales cargados. Cuando se importen los resultados oficiales del Ministerio del Interior de las elecciones europeas, aquí aparecerá el mapa de voto por provincia.</p>';
      $('vTotCard').hidden = true; return;
    }
    $('vE').innerHTML = es.map(function (e) { return '<option value="' + e + '">' + esc(D.resultados[e].nombre) + '</option>'; }).join('');
    $('vE').onchange = function () { fillParty(); drawVotes(); }; $('vP').onchange = drawVotes;
    map = L.map('map', { zoomControl: true, attributionControl: false, scrollWheelZoom: false, zoomSnap: .25 }).setView([40.1, -3.6], 5.5);
    $('can').onclick = function () { map.setView([28.3, -15.9], 6.5); }; $('pen').onclick = function () { map.setView([40.1, -3.6], 5.5); };
    fillParty(); drawVotes(); drawTotals();
  }
  function porClave(v) { var o = {}; Object.keys(v).forEach(function (s) { var k = pk(s); o[k] = (o[k] || 0) + v[s]; }); return o; }
  function fillParty() {
    var r = ejecuta($('vE').value), t = porClave(r.total), ks = Object.keys(t).sort(function (a, b) { return t[b] - t[a]; });
    $('vP').innerHTML = '<option value="">Partido ganador de cada provincia</option>' + ks.map(function (k) { return '<option value="' + k + '">' + esc(nm(k)) + '</option>'; }).join('');
  }
  function drawVotes() {
    var eid = $('vE').value, r = ejecuta(eid), pk1 = $('vP').value, dat = {}, max = 0;
    Object.keys(r.prov).forEach(function (c) {
      var t = porClave(r.prov[c]), s = 0, ganador = '', gv = -1; Object.keys(t).forEach(function (k) { s += t[k]; if (t[k] > gv) { gv = t[k]; ganador = k; } });
      dat[c] = { s: s, t: t, g: ganador, pct: pk1 ? (t[pk1] || 0) / (s || 1) : gv / (s || 1) }; if (dat[c].pct > max) max = dat[c].pct;
    });
    if (layer) map.removeLayer(layer);
    layer = L.geoJSON(GJ, {
      style: function (f) {
        var d = dat[f.properties.c]; if (!d) return { color: '#1f2937', weight: 1, fillColor: '#101722', fillOpacity: 1 };
        var k = pk1 || d.g, a = .25 + .7 * (pk1 ? d.pct / (max || 1) : Math.min(1, (d.pct - .2) / .4));
        return { color: '#05070a', weight: 1, fillColor: col(k), fillOpacity: Math.max(.2, Math.min(.95, a)) };
      },
      onEachFeature: function (f, l) {
        var d = dat[f.properties.c];
        l.bindTooltip(esc(f.properties.n) + (d ? ' · ' + (pk1 ? esc(nm(pk1)) : 'gana ' + esc(nm(d.g))) + ' ' + (d.pct * 100).toFixed(1).replace('.', ',') + ' %' : ''), { sticky: true });
      }
    }).addTo(map);
    var ord = Object.keys(dat).sort(function (a, b) { return dat[b].pct - dat[a].pct; });
    $('vList').innerHTML = ord.map(function (c) { var d = dat[c]; return '<div class="pr" style="--c:' + col(pk1 || d.g) + ';cursor:default"><i></i><span><b>' + esc(PN[c] || c) + '</b><small>' + (pk1 ? '' : 'Gana ' + esc(nm(d.g)) + ' · ') + (d.pct * 100).toFixed(1).replace('.', ',') + ' % de los votos a candidaturas</small></span></div>'; }).join('');
    $('vSub').textContent = r.nombre;
    $('vLg').innerHTML = pk1 ? '<span><i style="background:' + col(pk1) + '"></i>' + esc(nm(pk1)) + ': más intenso = más voto</span>' : Object.keys(dat).map(function (c) { return dat[c].g; }).filter(function (k, i, a) { return a.indexOf(k) === i; }).map(function (k) { return '<span><i style="background:' + col(k) + '"></i>' + esc(nm(k)) + '</span>'; }).join('');
    $('vDisc').textContent = 'Porcentaje sobre los votos a candidaturas de cada provincia (sin blancos ni nulos). Las elecciones europeas son una sola circunscripción: el reparto de escaños se hace con el total nacional. Fuente: Ministerio del Interior (resultados por municipio).' + (r.votantes && r.censo ? ' Participación: ' + (r.votantes / r.censo * 100).toFixed(1).replace('.', ',') + ' %.' : '');
  }
  function drawTotals() {
    var es = Object.keys(D.resultados).sort(), last = D.resultados[es[es.length - 1]], t = porClave(last.total), tot = 0;
    Object.keys(t).forEach(function (k) { tot += t[k]; });
    var ks = Object.keys(t).sort(function (a, b) { return t[b] - t[a]; });
    $('vTot').innerHTML = '<p class="sub" style="margin-bottom:8px">' + esc(last.nombre) + '</p>' + ks.slice(0, 10).map(function (k) { return '<div class="pr" style="--c:' + col(k) + ';cursor:default"><i></i><span><b>' + esc(nm(k)) + '</b><small>' + fnum(t[k]) + ' votos · ' + (t[k] / tot * 100).toFixed(1).replace('.', ',') + ' %</small></span></div>'; }).join('');
    if (es.length < 2) return;
    var top = ks.slice(0, 6), labels = es.map(function (e) { return e.split('-')[1]; });
    var ds = top.map(function (k) { return { label: nm(k), borderColor: col(k), backgroundColor: col(k), tension: .25, data: es.map(function (e) { var x = porClave(D.resultados[e].total), s = 0; Object.keys(x).forEach(function (q) { s += x[q]; }); return +((x[k] || 0) / (s || 1) * 100).toFixed(1); }) }; });
    if (chartV) chartV.destroy();
    chartV = new Chart($('chV'), { type: 'line', data: { labels: labels, datasets: ds }, options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { labels: { color: '#8b97a8' } } }, scales: { x: { ticks: { color: '#8b97a8' }, grid: { color: '#1f2937' } }, y: { ticks: { color: '#8b97a8', callback: function (v) { return v + ' %'; } }, grid: { color: '#1f2937' } } } } });
  }

  /* ───── Histórico ───── */
  function fillSel() {
    var ls = Object.keys(D.legislaturas).map(Number).sort(function (a, b) { return a - b; });
    var opts = ls.map(function (n) { return '<option value="' + n + '">' + esc(legName(n)) + '</option>'; }).join('');
    $('hA').innerHTML = opts; $('hB').innerHTML = opts; $('hA').value = ls[ls.length - 2]; $('hB').value = ls[ls.length - 1];
    $('hA').onchange = $('hB').onchange = drawComp;
  }
  function personasDe(l) { var o = {}; D.mandatos.forEach(function (m) { if (m.l === l) o[m.p] = m; }); return o; }
  function drawHist() {
    var ls = Object.keys(D.legislaturas).map(Number).sort(function (a, b) { return a - b; }), cnt = {}, ks = {};
    ls.forEach(function (l) { cnt[l] = {}; });
    D.mandatos.forEach(function (m) { cnt[m.l][m.k] = (cnt[m.l][m.k] || 0) + 1; ks[m.k] = (ks[m.k] || 0) + 1; });
    var order = Object.keys(ks).sort(function (a, b) { return ks[b] - ks[a]; });
    if (chart) chart.destroy();
    chart = new Chart($('ch'), { type: 'bar', data: { labels: ls.map(function (l) { return ROM[l]; }), datasets: order.map(function (k) { return { label: nm(k), backgroundColor: col(k), data: ls.map(function (l) { return cnt[l][k] || 0; }) }; }) },
      options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { labels: { color: '#8b97a8' } }, tooltip: { mode: 'index' } }, scales: { x: { stacked: true, ticks: { color: '#8b97a8' }, grid: { color: '#1f2937' } }, y: { stacked: true, ticks: { color: '#8b97a8' }, grid: { color: '#1f2937' } } } } });
    drawComp();
  }
  function drawComp() {
    var a = +$('hA').value, b = +$('hB').value, A = personasDe(a), B = personasDe(b), ent = [], sal = [], cont = [];
    Object.keys(B).forEach(function (p) { (A[p] ? cont : ent).push(p); }); Object.keys(A).forEach(function (p) { if (!B[p]) sal.push(p); });
    var srt = function (arr) { return arr.sort(function (x, y) { return D.personas[x].n.localeCompare(D.personas[y].n, 'es'); }); };
    $('hSum').textContent = a === b ? 'Elige dos legislaturas distintas.' : ent.length + ' entran, ' + sal.length + ' salen y ' + cont.length + ' repiten entre ' + legName(a) + ' y ' + legName(b) + '.';
    var col3 = function (t, arr, M) { return '<div><h3>' + t + ' <span>' + arr.length + '</span></h3><div class="list" style="max-height:340px">' + (arr.length ? srt(arr).map(function (p) { var m = M[p]; return '<button class="pr" data-p="' + esc(p) + '" style="--c:' + col(m.k) + '"><i></i><span><b>' + esc(D.personas[p].n) + '</b><small>' + esc(m.pt || '—') + '</small></span></button>'; }).join('') : '<p class="empty">Nadie.</p>') + '</div></div>'; };
    $('hCmp').innerHTML = a === b ? '' : col3('Entran', ent, B) + col3('Salen', sal, A) + col3('Repiten', cont, B);
    $('hCmp').querySelectorAll('button').forEach(function (x) { x.onclick = function () { openP(x.dataset.p); }; });
  }
})();
