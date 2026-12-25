/* Brújula: panel del oro. Lee /brujula/data/oro.json (scripts/brujula/build_oro.py). */
(function () {
  var $ = function (s) { return document.querySelector(s); };
  var ONZA = 31.1034768, MES = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic'];
  var COL = { oro: '#f5b942', blue: '#60a5fa', mut: '#8e9ab3', line: '#1c2740' };
  function n(v, d) { return v === null || v === undefined ? '–' : v.toLocaleString('es-ES', { minimumFractionDigits: d, maximumFractionDigits: d, useGrouping: 'always' }); }
  function pct(v) { return v === null || v === undefined ? '–' : (v > 0 ? '+' : '') + n(v, 1) + ' %'; }
  function cls(v) { return v > 0 ? 'up' : v < 0 ? 'dn' : 'fl'; }
  function fecha(s) { var p = s.split('-'); return (p[2] ? +p[2] + ' ' : '') + MES[p[1] - 1] + ' ' + p[0]; }
  function botones(el, ops, activo, fn) {
    el.innerHTML = '';
    ops.forEach(function (o) {
      var b = document.createElement('button');
      b.type = 'button'; b.textContent = o[1]; b.setAttribute('aria-pressed', String(o[0] === activo));
      b.onclick = function () {
        el.querySelectorAll('button').forEach(function (x) { x.setAttribute('aria-pressed', String(x === b)); });
        fn(o[0]);
      };
      el.appendChild(b);
    });
  }
  function linea(el, labels, sets, dec, sufijo, leyenda) {
    return new Chart(el, {
      type: 'line',
      data: { labels: labels, datasets: sets.map(function (s) { return { label: s[0], data: s[1], borderColor: s[2], backgroundColor: s[2], borderWidth: 2, pointRadius: 0, pointHoverRadius: 4, tension: 0 }; }) },
      options: {
        maintainAspectRatio: false, animation: false, interaction: { mode: 'index', intersect: false },
        plugins: { legend: { display: leyenda }, tooltip: { callbacks: { label: function (c) { return ' ' + c.dataset.label + ': ' + n(c.parsed.y, dec) + sufijo; } } } },
        scales: { x: { ticks: { maxTicksLimit: 8, maxRotation: 0 }, grid: { display: false } }, y: { ticks: { callback: function (v) { return n(v, 0); } } } }
      }
    });
  }

  fetch('/brujula/data/oro.json').then(function (r) {
    if (!r.ok) throw new Error('HTTP ' + r.status);
    return r.json();
  }).then(function (d) {
    var e = d.eur, u = d.usd;
    $('#fecha').textContent = 'Cierre: ' + fecha(d.fecha) + ' · 1 € = ' + n(d.cambio, 4) + ' $';
    function kpi(t, v, c, s) { return '<div class="kpi"><span>' + t + '</span><b>' + v + '</b><small class="' + c + '">' + s + '</small></div>'; }
    $('#kpis').innerHTML =
      kpi('Gramo de oro puro', n(e.gramo, 2) + ' €', cls(e.d1), pct(e.d1) + ' en la sesión') +
      kpi('Gramo de 18 quilates', n(e.gramo18, 2) + ' €', '', 'Valor del metal (75 % de oro)') +
      kpi('Onza en euros', n(e.onza, 0) + ' €', cls(e.a1), pct(e.a1) + ' en 12 meses') +
      kpi('Onza en dólares', n(u.onza, 0) + ' $', cls(u.a1), pct(u.a1) + ' en 12 meses') +
      kpi('Desde el máximo', n(e.desde_maximo, 1) + ' %', '', 'Récord en euros: ' + n(e.maximo.valor / ONZA, 2) + ' €/g (' + fecha(e.maximo.fecha) + ')');

    Chart.defaults.color = COL.mut; Chart.defaults.font.family = 'Inter, system-ui, sans-serif'; Chart.defaults.borderColor = COL.line;

    var UNI = { g: ['€/gramo', 2, 1 / ONZA, 2, ' €'], e: ['€/onza', 2, 1, 0, ' €'], u: ['$/onza', 1, 1, 0, ' $'] };
    var st = { u: 'g', r: 12 }, evo;
    function pintar() {
      var U = UNI[st.u], filas = st.r ? d.diario : d.mensual;
      if (st.r) {
        var f = new Date(d.fecha + 'T00:00:00Z'); f.setUTCMonth(f.getUTCMonth() - st.r);
        var desde = f.toISOString().slice(0, 10);
        filas = filas.filter(function (x) { return x[0] >= desde; });
      }
      if (evo) evo.destroy();
      evo = linea($('#evo'), filas.map(function (x) { return fecha(x[0]); }), [['Oro', filas.map(function (x) { return x[U[1]] * U[2]; }), COL.oro]], U[3], U[4], false);
    }
    botones($('#unidad'), Object.keys(UNI).map(function (k) { return [k, UNI[k][0]]; }), st.u, function (k) { st.u = k; pintar(); });
    botones($('#rango'), [[1, '1 mes'], [6, '6 meses'], [12, '1 año'], [60, '5 años'], [0, 'Desde 2000']], st.r, function (k) { st.r = k; pintar(); });
    pintar();

    var cmp;
    function comparar(anios) {
      var m = d.mensual.slice(anios ? -(anios * 12 + 1) : 0);
      function idx(c) { return m.map(function (x) { return x[c] === null ? null : x[c] / m[0][c] * 100; }); }
      if (cmp) cmp.destroy();
      cmp = linea($('#cmp'), m.map(function (x) { return fecha(x[0]); }), [['Oro (en euros)', idx(2), COL.oro], ['IBEX 35 (sin dividendos)', idx(3), COL.blue], ['Precios de consumo', idx(4), COL.mut]], 0, '', true);
      $('#cmpnota').textContent = 'Base 100 en ' + fecha(m[0][0]) + '. El resultado depende mucho del punto de partida. El IBEX no incluye dividendos, así que su rentabilidad real fue mayor. Precios hasta ' + fecha(d.ipca_hasta) + '.';
    }
    botones($('#base'), [[5, '5 años'], [10, '10 años'], [0, 'Desde 2000']], 10, comparar);
    comparar(10);

    $('#var').innerHTML = [['d1', '1 día'], ['m1', '1 mes'], ['m6', '6 meses'], ['ytd', 'En el año'], ['a1', '12 meses'], ['a5', '5 años'], ['a10', '10 años']].map(function (p) {
      var x = e[p[0]], y = u[p[0]], c = ((1 + x / 100) / (1 + y / 100) - 1) * 100;
      return '<tr><td>' + p[1] + '</td><td class="' + cls(x) + '">' + pct(x) + '</td><td class="' + cls(y) + '">' + pct(y) + '</td><td>' + pct(c) + '</td></tr>';
    }).join('');
  }).catch(function (e) {
    var m = $('#err'); m.hidden = false; m.textContent = 'No se pudieron cargar los datos: ' + e.message;
  });
})();
