/* Brújula: paneles de población, causas de muerte y virus. Lee poblacion.json y mortalidad.json (scripts/brujula/build_poblacion.py). */
(function () {
  var $ = function (s) { return document.querySelector(s); };
  var COL = { acc: '#f5b942', blue: '#60a5fa', ok: '#34d399', bad: '#f87171', vio: '#a78bfa', mut: '#8e9ab3', line: '#1c2740' };
  var PAL = ['#f5b942', '#60a5fa', '#34d399', '#f87171', '#a78bfa', '#fb923c', '#22d3ee', '#8e9ab3'];
  var MES = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic'];
  function n(v, d) { return v === null || v === undefined || isNaN(v) ? '–' : v.toLocaleString('es-ES', { minimumFractionDigits: d || 0, maximumFractionDigits: d || 0, useGrouping: 'always' }); }
  function pct(a, b, d) { return n(a / b * 100, d === undefined ? 1 : d) + ' %'; }
  function varp(a, b) { if (!b) return '–'; var v = (a / b - 1) * 100; return (v > 0 ? '+' : '') + n(v, 1) + ' %'; }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function kpi(t, v, s) { return '<div class="kpi"><span>' + t + '</span><b>' + v + '</b><small>' + s + '</small></div>'; }
  function suma(a) { return a.reduce(function (x, y) { return x + y; }, 0); }
  function fin(a) { return a[a.length - 1]; }
  function botones(sel, ops, activo, fn) {
    var el = $(sel); el.innerHTML = '';
    ops.forEach(function (o) {
      var b = document.createElement('button');
      b.type = 'button'; b.textContent = o[1]; b.setAttribute('aria-pressed', String(o[0] === activo));
      b.onclick = function () { el.querySelectorAll('button').forEach(function (x) { x.setAttribute('aria-pressed', String(x === b)); }); fn(o[0]); };
      el.appendChild(b);
    });
  }
  var charts = {};
  function chart(id, cfg) { if (charts[id]) charts[id].destroy(); cfg.options = Object.assign({ maintainAspectRatio: false, animation: false }, cfg.options); charts[id] = new Chart($('#' + id), cfg); }
  function tip(d, suf) { return { callbacks: { label: function (c) { var v = c.chart.options.indexAxis === 'y' ? c.parsed.x : c.parsed.y; return ' ' + c.dataset.label + ': ' + n(Math.abs(v), d) + (suf || ''); } } }; }
  function lineas(id, labels, sets, d, suf, y) {
    chart(id, { type: 'line', data: { labels: labels, datasets: sets.map(function (s) { return { label: s[0], data: s[1], borderColor: s[2], backgroundColor: s[2], borderWidth: 2, pointRadius: 0, pointHoverRadius: 4 }; }) },
      options: { interaction: { mode: 'index', intersect: false }, plugins: { legend: { display: sets.length > 1 }, tooltip: tip(d, suf) },
        scales: { x: { ticks: { maxTicksLimit: 9, maxRotation: 0 }, grid: { display: false } }, y: Object.assign({ ticks: { callback: function (v) { return n(v, v % 1 ? 1 : 0); } } }, y || {}) } } });
  }
  function barras(id, labels, sets, d, suf, horiz, extra) {
    var val = { ticks: { callback: function (v) { return n(Math.abs(v)); } } }, cat = { grid: { display: false } };
    chart(id, { type: 'bar', data: { labels: labels, datasets: sets.map(function (s) { return { label: s[0], data: s[1], backgroundColor: s[2] }; }) },
      options: Object.assign({ indexAxis: horiz ? 'y' : 'x', plugins: { legend: { display: sets.length > 1 }, tooltip: tip(d, suf) }, scales: horiz ? { x: val, y: Object.assign({ ticks: { autoSkip: false } }, cat) } : { x: cat, y: val } }, extra || {}) });
  }

  function poblacion(p) {
    var s = p.serie, u = s.filter(function (x) { return x[0] === p.fecha; })[0], a1 = s.filter(function (x) { return x[0] === (+p.fecha.slice(0, 4) - 1) + '-01-01'; })[0];
    var N = p.nacionalidad, ex = fin(N.serie), mv = fin(p.movimiento), es = fin(p.estructura), ev = fin(p.esperanza);
    $('#fecha').textContent = 'Población a 1 de enero de ' + p.fecha.slice(0, 4) + ' · INE';
    $('#kpis').innerHTML = kpi('Habitantes', n(u[1]), varp(u[1], a1[1]) + ' en un año') + kpi('Mujeres', pct(u[3], u[1]), n(u[3] - u[2]) + ' más que hombres') +
      kpi('Nacionalidad extranjera', n(ex[2], 1) + ' %', n(ex[1]) + ' personas') + kpi('65 años o más', n(es[2], 1) + ' %', 'Menores de 15: ' + n(es[1], 1) + ' %') +
      kpi('Crecimiento natural ' + mv[0], n(mv[1] - mv[2]), n(mv[1]) + ' nacimientos y ' + n(mv[2]) + ' muertes') + kpi('Esperanza de vida ' + ev[0], n(ev[1], 1) + ' años', 'Mujeres ' + n(ev[3], 1) + ' · Hombres ' + n(ev[2], 1));
    function evo(k) {
      var f = function (i) { return s.map(function (x) { return x[i] / 1e6; }); };
      lineas('evo', s.map(function (x) { return MES[x[0].slice(5, 7) - 1] + ' ' + x[0].slice(0, 4); }), k === 't' ? [['Población', f(1), COL.acc]] : [['Mujeres', f(3), COL.acc], ['Hombres', f(2), COL.blue]], 2, ' millones');
    }
    botones('#sexo', [['t', 'Total'], ['s', 'Por sexo']], 't', evo); evo('t');
    var ys = Object.keys(p.piramide).sort(), g = p.grupos_edad.slice().reverse();
    function pir(y) {
      var d = p.piramide[y], t = suma(d.h) + suma(d.m), f = function (a, k) { return a.map(function (v) { return v / t * 100 * k; }).reverse(); };
      barras('pir', g, [['Hombres', f(d.h, -1), COL.blue], ['Mujeres', f(d.m, 1), COL.acc]], 1, ' % de la población', true,
        { scales: { x: { stacked: true, min: -6, max: 6, ticks: { callback: function (v) { return n(Math.abs(v)) + ' %'; } } }, y: { stacked: true, grid: { display: false }, ticks: { autoSkip: false } } } });
    }
    botones('#anio', ys.map(function (y) { return [y, y]; }), fin(ys), pir); pir(fin(ys));
    lineas('edad', p.estructura.map(function (x) { return x[0]; }), [['65 años o más', p.estructura.map(function (x) { return x[2]; }), COL.acc], ['Menores de 15', p.estructura.map(function (x) { return x[1]; }), COL.blue]], 1, ' %', { min: 0 });
    function ext(k) { lineas('ext', N.serie.map(function (x) { return x[0]; }), [[k === 'p' ? 'Población extranjera' : 'Personas extranjeras', N.serie.map(function (x) { return k === 'p' ? x[2] : x[1] / 1e6; }), COL.acc]], k === 'p' ? 1 : 2, k === 'p' ? ' %' : ' millones', { min: 0 }); }
    botones('#extm', [['p', '% de la población'], ['n', 'Millones']], 'p', ext); ext('p');
    var c = Object.keys(N.continentes).sort(function (a, b) { return N.continentes[b] - N.continentes[a]; });
    barras('cont', c, [['Personas', c.map(function (k) { return N.continentes[k]; }), COL.acc]], 0, '', true);
    $('#nac').innerHTML = N.paises.map(function (x) { return '<tr><td>' + esc(x.n) + '</td><td>' + n(x.t) + '</td><td>' + pct(x.t, ex[1]) + '</td><td>' + pct(x.m, x.t) + '</td><td>' + varp(x.t, x.hace1) + '</td><td>' + varp(x.t, x.hace10) + '</td></tr>'; }).join('');
    var M = p.movimiento, neg = M.filter(function (x) { return x[1] < x[2]; }), desde = null;
    for (var i = M.length - 1; i >= 0 && M[i][1] < M[i][2]; i--) desde = M[i][0];
    lineas('mov', M.map(function (x) { return x[0]; }), [['Nacimientos', M.map(function (x) { return x[1]; }), COL.ok], ['Defunciones', M.map(function (x) { return x[2]; }), COL.bad]], 0, '', { min: 0 });
    $('#movn').textContent = desde ? 'Desde ' + desde + ' mueren cada año más personas de las que nacen: la población solo crece por la inmigración.' : '';
    lineas('vida', p.esperanza.map(function (x) { return x[0]; }), [['Mujeres', p.esperanza.map(function (x) { return x[3]; }), COL.acc], ['Hombres', p.esperanza.map(function (x) { return x[2]; }), COL.blue]], 1, ' años');
  }

  function mortalidad(m) {
    var T = m.total, t = fin(T.t), c = m.capitulos, k = T.t.length;
    $('#fecha').textContent = 'Año ' + m.anio + ' · datos ' + m.estado;
    $('#kpis').innerHTML = kpi('Muertes en ' + m.anio, n(t), varp(t, T.t[k - 2]) + ' en un año') + kpi('Por 100.000 habitantes', n(fin(T.tasa), 0), 'En 1980: ' + n(T.tasa[0], 0) + ' (población más joven)') +
      kpi('Primera causa', pct(c[0].t, t), c[0].n + ': ' + n(c[0].t)) + kpi('Segunda causa', pct(c[1].t, t), c[1].n + ': ' + n(c[1].t)) + kpi('85 años o más', pct(fin(m.edad_total), t), 'de las muertes') +
      '<a class="kpi" href="/brujula/virus/"><span>Virus</span><b>' + n(fin(m.virus.gripe.serie) + fin(m.virus.covid.serie)) + '</b><small>muertes por gripe y COVID-19. Ver detalle</small></a>';
    function cap(s) { var l = c.filter(function (x) { return x[s] >= 100; }).sort(function (a, b) { return b[s] - a[s]; }); barras('cap', l.map(function (x) { return x.n; }), [['Muertes', l.map(function (x) { return x[s]; }), s === 'h' ? COL.blue : COL.acc]], 0, '', true); }
    botones('#sexo', [['t', 'Total'], ['h', 'Hombres'], ['m', 'Mujeres']], 't', cap); cap('t');
    var prin = ['Tumores', 'Sistema circulatorio', 'Sistema respiratorio', 'Causas externas', 'Sistema nervioso', 'Trastornos mentales', 'Infecciosas y parasitarias'], by = {};
    c.forEach(function (x) { by[x.n] = x; });
    var sets = prin.map(function (q, i) { return [q, m.edades.map(function (_, j) { return by[q].edad[j] / m.edad_total[j] * 100; }), PAL[i]]; });
    sets.push(['Resto', m.edades.map(function (_, j) { return 100 - suma(sets.map(function (s) { return s[1][j]; })); }), PAL[7]]);
    barras('edad', m.edades, sets, 1, ' %', false, { plugins: { legend: { position: 'bottom', labels: { boxWidth: 12 } }, tooltip: tip(1, ' %') }, scales: { x: { stacked: true, grid: { display: false } }, y: { stacked: true, max: 100, ticks: { callback: function (v) { return v + ' %'; } } } } });
    var sel = $('#causa'); sel.innerHTML = '<option value="-1">Todas las causas</option>' + c.map(function (x, i) { return '<option value="' + i + '">' + esc(x.n) + '</option>'; }).join('');
    function evo() { var i = +sel.value; lineas('evo', m.anios, [[i < 0 ? 'Todas las causas' : c[i].n, i < 0 ? T.t : c[i].serie, COL.acc]], 0, ' muertes', { min: 0 }); }
    sel.onchange = evo; evo();
    $('#esp').innerHTML = m.especificas.map(function (x) { return '<tr><td>' + esc(x.n) + '</td><td>' + n(x.t) + '</td><td>' + pct(x.t, t) + '</td><td>' + n(x.h) + '</td><td>' + n(x.m) + '</td><td>' + varp(x.t, x.hace1) + '</td><td>' + varp(x.t, x.hace10) + '</td></tr>'; }).join('');
  }

  function virus(m) {
    var V = { gripe: ['Gripe', COL.acc], covid: ['COVID-19', COL.bad], hepatitis: ['Hepatitis víricas', COL.ok], vih: ['VIH/sida', COL.vio], neumonia: ['Neumonía (cualquier origen)', COL.mut] };
    var K = Object.keys(V), t = fin(m.total.t), k = m.anios.length;
    function cur(x) { return fin(m.virus[x].serie); }
    function maxi(x) { var s = m.virus[x].serie, v = Math.max.apply(null, s); return [m.anios[s.indexOf(v)], v]; }
    var g = maxi('gripe'), cv = maxi('covid'), cuatro = cur('gripe') + cur('covid') + cur('hepatitis') + cur('vih');
    $('#fecha').textContent = 'Año ' + m.anio + ' · datos ' + m.estado;
    $('#kpis').innerHTML = kpi('Gripe ' + m.anio, n(cur('gripe')), g[0] === m.anio ? 'La cifra más alta desde 1980' : 'Máximo: ' + n(g[1]) + ' en ' + g[0]) + kpi('COVID-19 ' + m.anio, n(cur('covid')), 'En ' + cv[0] + ': ' + n(cv[1])) +
      kpi('VIH/sida ' + m.anio, n(cur('vih')), 'Máximo: ' + n(maxi('vih')[1]) + ' en ' + maxi('vih')[0]) + kpi('Hepatitis víricas ' + m.anio, n(cur('hepatitis')), 'Máximo: ' + n(maxi('hepatitis')[1]) + ' en ' + maxi('hepatitis')[0]) +
      kpi('Los cuatro juntos', pct(cuatro, t), n(cuatro) + ' de ' + n(t) + ' muertes');
    var st = { v: 'gripe', m: 'serie' };
    function evo() {
      var i0 = st.v === 'covid' ? m.anios.indexOf(2020) : 0, x = V[st.v];
      barras('evo', m.anios.slice(i0), [[x[0], m.virus[st.v][st.m].slice(i0), x[1]]], st.m === 'tasa' ? 2 : 0, st.m === 'tasa' ? ' por 100.000 hab.' : ' muertes', false, { scales: { x: { grid: { display: false }, ticks: { maxTicksLimit: 12, maxRotation: 0 } }, y: { ticks: { callback: function (v) { return n(v, v % 1 ? 1 : 0); } } } } });
      $('#evon').textContent = { gripe: 'La gripe casi desapareció en 2021, con las medidas contra la COVID-19 (' + n(m.virus.gripe.serie[m.anios.indexOf(2021)]) + ' muertes).' + (m.virus.gripe.serie.slice(m.anios.indexOf(2021)).every(function (v, i, a) { return !i || v > a[i - 1]; }) ? ' Las muertes han subido cada año desde entonces.' : ''), covid: 'En 2020, ' + n(cv[1]) + ' personas murieron por COVID-19 (virus identificado o sospechoso).',
        hepatitis: 'Sobre todo hepatitis B y C, que causan la muerte tras años de infección. No incluye las muertes por cirrosis o cáncer de hígado asignadas a esas causas.', vih: 'Los tratamientos combinados que se extendieron desde 1996 redujeron las muertes con rapidez.',
        neumonia: 'La neumonía no es un virus: puede tener origen vírico, bacteriano o sin determinar. Se muestra solo como contexto.' }[st.v];
    }
    botones('#virus', K.map(function (x) { return [x, x === 'neumonia' ? 'Neumonía' : V[x][0]]; }), 'gripe', function (x) { st.v = x; evo(); });
    botones('#medida', [['serie', 'Muertes'], ['tasa', 'Por 100.000 hab.']], 'serie', function (x) { st.m = x; evo(); });
    evo();
    barras('edad', m.edades, ['gripe', 'covid', 'vih', 'hepatitis'].map(function (x) { var e = m.virus[x].edad, s = suma(e); return [V[x][0], e.map(function (v) { return v / s * 100; }), V[x][1]]; }), 1, ' % de sus muertes', false, { scales: { x: { grid: { display: false } }, y: { ticks: { callback: function (v) { return v + ' %'; } } } } });
    $('#tab').innerHTML = K.map(function (x) { var d = m.virus[x], a = cur(x), q = maxi(x); return '<tr><td>' + V[x][0] + '</td><td>' + n(a) + '</td><td>' + pct(a, t, 2) + '</td><td>' + n(fin(d.tasa), 2) + '</td><td>' + n(d.h) + '</td><td>' + n(d.m) + '</td><td>' + n(d.serie[k - 2]) + '</td><td>' + q[0] + ' (' + n(q[1]) + ')</td></tr>'; }).join('');
    var M = m.mensual;
    lineas('mes', M.map(function (x) { return MES[x[0].slice(5) - 1] + ' ' + x[0].slice(0, 4); }), [['Defunciones', M.map(function (x) { return x[1]; }), COL.acc]], 0, '');
    var mx = M.reduce(function (a, b) { return b[1] > a[1] ? b : a; });
    $('#mesn').textContent = 'Los picos se repiten cada invierno, cuando coinciden la gripe, otros virus respiratorios y el frío. El mes con más muertes fue ' + MES[mx[0].slice(5) - 1] + ' de ' + mx[0].slice(0, 4) + ' (' + n(mx[1]) + ').';
    var h = m.hantavirus;
    $('#hanta').innerHTML = '<b>Hantavirus.</b> El INE no lo publica por separado. En el brote de 2026 en un crucero hubo ' + h.casos + ' casos y ' + h.fallecidos + ' muertes en todo el mundo. En España se confirmaron ' + h.casos_espana + ' casos, ambos dados de alta, y ninguna muerte, según el <a href="' + h.url + '" style="color:var(--acc)">informe final del Ministerio de Sanidad</a>.';
  }

  Chart.defaults.color = COL.mut; Chart.defaults.font.family = 'Inter, system-ui, sans-serif'; Chart.defaults.borderColor = COL.line;
  var page = document.body.getAttribute('data-page');
  // La fuente se carga antes de dibujar: si llega después, Chart.js mide mal y corta las etiquetas
  var fuente = document.fonts ? document.fonts.load('12px Inter').catch(function () {}) : null;
  fetch('/brujula/data/' + (page === 'poblacion' ? 'poblacion' : 'mortalidad') + '.json').then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
    .then(function (d) { return Promise.resolve(fuente).then(function () { return d; }); })
    .then({ poblacion: poblacion, mortalidad: mortalidad, virus: virus }[page])
    .catch(function (e) { var x = $('#err'); x.hidden = false; x.textContent = 'No se pudieron cargar los datos: ' + e.message; });
})();
