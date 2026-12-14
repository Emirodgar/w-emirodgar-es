/* Observatorio del Gasto Público · bloques con fuentes españolas (IGAE, INE, Banco de España, BDNS).
   app.js llama a cada función con su bloque de datos y un juego de utilidades (h). */
(function () {
  'use strict';

  function el(id) { return document.getElementById(id); }
  function selAnios(id, anios, valor, etiqueta) {
    return '<label class="gp-lab" for="' + id + '">Año</label><select class="gp-select" id="' + id + '">' +
      anios.map(function (a) { return '<option value="' + a + '"' + (a === valor ? ' selected' : '') + '>' + etiqueta(a) + '</option>'; }).join('') + '</select>';
  }
  function seg(ctrl, opciones, valor) {
    return '<div class="gp-seg" role="group" data-local="' + ctrl + '">' + opciones.map(function (o) {
      return '<button type="button" data-v="' + o[0] + '" aria-pressed="' + (o[0] === valor) + '">' + o[1] + '</button>';
    }).join('') + '</div>';
  }
  function onSeg(root, fn) {
    root.querySelectorAll('[data-local]').forEach(function (s) {
      s.addEventListener('click', function (ev) {
        var b = ev.target.closest('button'); if (!b) return;
        s.querySelectorAll('button').forEach(function (x) { x.setAttribute('aria-pressed', x === b ? 'true' : 'false'); });
        fn(s.getAttribute('data-local'), b.getAttribute('data-v'));
      });
    });
  }
  function barrasH(h, id, filas, opts) {
    var c = h.chart(id); if (!c) return;
    var o = h.base();
    o.grid.right = opts.right || 70;
    o.tooltip.formatter = opts.tooltip;
    o.xAxis = h.axisY(opts.axis || h.compact);
    o.yAxis = { type: 'category', data: filas.map(function (f) { return f.nombre; }), axisTick: { show: false }, axisLine: { show: false },
      axisLabel: { color: h.css('--ink-2'), fontSize: 11, width: opts.labelWidth || 220, overflow: 'truncate',
        formatter: function (v) { return opts.destacar && opts.destacar(v) ? '{b|' + v + '}' : v; }, rich: { b: { fontWeight: 700, color: h.css('--ink') } } } };
    o.series = [{ type: 'bar', barWidth: '62%', data: filas.map(function (f) { return { value: f.valor, itemStyle: { color: f.color || h.css('--s1'), borderRadius: [0, 4, 4, 0] } }; }),
      label: { show: true, position: 'right', color: h.css('--ink-2'), fontSize: 11, formatter: function (p) { return opts.label(p.value); } } }];
    if (opts.media != null) {
      o.series[0].markLine = { silent: true, symbol: 'none', lineStyle: { color: h.css('--ink'), type: 'solid', width: 1 },
        label: { formatter: opts.mediaLabel, color: h.css('--ink-2'), fontSize: 10, position: 'end' }, data: [{ xAxis: opts.media }] };
    }
    c.setOption(o);
  }
  function anioLabel(E) { return function (a) { var x = E[a]; return a + (x.mes < 12 ? ' (hasta ' + ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic'][x.mes - 1] + '.)' : x.provisional ? ' (avance)' : ''); }; }

  // ------------------------------------------------------------------ ministerios
  function ministerios(E, h) {
    var anios = Object.keys(E).sort().reverse();
    var def = anios.find(function (a) { return E[a].mes === 12; }) || anios[0];
    var st = { anio: def, medida: 'orn' };
    var root = el('ministeriosBody');
    root.innerHTML = '<div class="gp-card"><div class="gp-ctrls">' + selAnios('minAnio', anios, def, anioLabel(E)) +
      '<span class="gp-lab" style="margin-left:8px">Medida</span>' + seg('medida', [['orn', 'Gastado'], ['ini', 'Presupuestado']], 'orn') + '</div>' +
      '<div class="gp-chart" id="chMin" style="height:760px" role="img" aria-label="Gasto del Estado por ministerio"></div>' +
      '<p class="gp-insight" id="insMin"></p>' +
      '<p class="gp-note">«Gastado» son las obligaciones reconocidas netas: gasto comprometido y exigible al cierre. Las secciones no ministeriales (Deuda pública, Clases pasivas, Sistemas de financiación de entes territoriales, Relaciones financieras con la UE) concentran buena parte del presupuesto del Estado. Los nombres de los ministerios cambian con cada Gobierno, así que la comparación entre años se hace mejor por funciones, arriba.</p>' +
      '<details class="gp-data"><summary>Ver todas las secciones en tabla</summary><div class="gp-table-wrap" id="tabMin"></div></details></div>';
    function pinta() {
      var x = E[st.anio], m = st.medida;
      var secs = Object.keys(x.secciones).map(function (k) { var s = x.secciones[k]; return { cod: k, nombre: s.nombre.replace(/^Ministerio (de |del |para )(la |el )?/i, function (t) { return t; }), valor: s[m], s: s }; });
      var tot = secs.reduce(function (t, s) { return t + s.valor; }, 0);
      secs.sort(function (a, b) { return a.valor - b.valor; });
      var esMin = function (n) { return /^Ministerio/i.test(n); };
      barrasH(h, 'chMin', secs.map(function (s) { return { nombre: s.nombre, valor: s.valor, color: esMin(s.nombre) ? h.css('--s1') : h.css('--other') }; }), {
        right: 80, labelWidth: 300, label: function (v) { return h.mio(v); },
        tooltip: function (p) { var s = secs[p.dataIndex].s; return '<b>' + h.esc(p.name) + '</b><br>Presupuesto inicial: ' + h.mio(s.ini) + '<br>Presupuesto definitivo: ' + h.mio(s.def) + '<br>Gastado: ' + h.mio(s.orn) + ' (' + h.num(s.def ? s.orn / s.def * 100 : 0, 1) + ' % del definitivo)<br>' + h.num(p.value / tot * 100, 1) + ' % del total del Estado'; }
      });
      var mins = secs.filter(function (s) { return esMin(s.nombre); }).sort(function (a, b) { return b.valor - a.valor; });
      var noMin = secs.filter(function (s) { return !esMin(s.nombre); }).reduce(function (t, s) { return t + s.valor; }, 0);
      el('insMin').innerHTML = 'En ' + st.anio + ' el Estado ' + (m === 'orn' ? 'gastó' : 'presupuestó') + ' <b>' + h.mio(tot) + '</b>. Solo el ' + h.num(100 - noMin / tot * 100, 0) +
        ' % pasa por los ministerios; el ministerio con más dinero es <b>' + mins[0].nombre.replace(/^Ministerio (de |del |para )/, '') + '</b> (' + h.mio(mins[0].valor) + '), seguido de ' + mins[1].nombre.replace(/^Ministerio (de |del |para )/, '') + ' y ' + mins[2].nombre.replace(/^Ministerio (de |del |para )/, '') + '.';
      var filas = secs.slice().reverse().map(function (s) {
        var e = s.s.def ? s.s.orn / s.s.def * 100 : null;
        return '<tr><td>' + s.cod + ' · ' + h.esc(s.s.nombre) + '</td><td>' + h.num(s.s.ini, 1) + '</td><td>' + h.num(s.s.def, 1) + '</td><td>' + h.num(s.s.orn, 1) + '</td><td>' + h.num(e, 1) + ' %</td></tr>';
      }).join('');
      el('tabMin').innerHTML = '<table class="gp-table"><thead><tr><th>Sección (' + st.anio + ')</th><th>Inicial (M€)</th><th>Definitivo (M€)</th><th>Gastado (M€)</th><th>Ejecución</th></tr></thead><tbody>' + filas + '</tbody></table>';
    }
    el('minAnio').addEventListener('change', function (ev) { st.anio = ev.target.value; pinta(); });
    onSeg(root, function (k, v) { st[k] = v; pinta(); });
    pinta();
  }

  // ------------------------------------------------------------------ ejecución
  function ejecucion(E, h) {
    var anios = Object.keys(E).sort();
    var cerrados = anios.filter(function (a) { return E[a].mes === 12; });
    var def = cerrados[cerrados.length - 1];
    var root = el('ejecucionBody');
    root.innerHTML = '<div class="gp-card"><h3>Presupuesto del Estado: inicial, definitivo y gastado</h3>' +
      '<p class="gp-card__d">Millones de euros corrientes. Sin presupuestos aprobados (2019, 2020, 2024, 2025 y 2026) se prorrogan los del año anterior y los créditos iniciales se repiten.</p>' +
      '<div class="gp-chart" id="chEjeTot" role="img" aria-label="Presupuesto inicial, definitivo y ejecutado por año"></div></div>' +
      '<div class="gp-card"><div class="gp-ctrls"><h3 style="margin:0;flex:1">Qué parte de su presupuesto gasta cada ministerio</h3>' + selAnios('ejeAnio', cerrados.slice().reverse(), def, anioLabel(E)) + '</div>' +
      '<p class="gp-card__d">Gastado sobre presupuesto definitivo. Por debajo del 100 % quedan créditos sin usar: proyectos que no se ejecutan o fondos que llegan tarde. Algunas secciones superan el 100 % (es posible, por ejemplo, con créditos ampliables); la cifra es la que publica la IGAE.</p>' +
      '<div class="gp-chart" id="chEjeMin" style="height:640px" role="img" aria-label="Porcentaje de ejecución por ministerio"></div><p class="gp-insight" id="insEje"></p></div>';
    // totales
    var c = h.chart('chEjeTot');
    if (c) {
      var o = h.base();
      var tot = function (a, k) { return Object.values(E[a].secciones).reduce(function (t, s) { return t + s[k]; }, 0); };
      o.legend = { top: 0, left: 0, textStyle: { color: h.css('--ink-2'), fontSize: 11 }, itemWidth: 10, itemHeight: 10, icon: 'roundRect' };
      o.grid.top = 36;
      o.tooltip.trigger = 'axis';
      o.tooltip.axisPointer = { type: 'shadow' };
      o.tooltip.formatter = function (ps) {
        var a = ps[0].axisValue.split('\n')[0];
        return '<b>' + anioLabel(E)(a) + '</b><br>' + ps.map(function (p) { return p.marker + p.seriesName + ': ' + h.mio(p.value); }).join('<br>') +
          '<br>Ejecución: ' + h.num(tot(a, 'orn') / tot(a, 'def') * 100, 1) + ' % del definitivo';
      };
      o.xAxis = h.axisX(anios.map(function (a) { return E[a].mes < 12 ? a + '\n(hasta ' + ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic'][E[a].mes - 1] + '.)' : a; }), { boundaryGap: true });
      o.yAxis = h.axisY(h.compact);
      var cols = [h.css('--other'), h.css('--s1'), h.css('--s2')];
      o.series = [['ini', 'Inicial'], ['def', 'Definitivo'], ['orn', 'Gastado']].map(function (k, i) {
        return { name: k[1], type: 'bar', color: cols[i], barGap: '8%', itemStyle: { borderRadius: [3, 3, 0, 0] }, data: anios.map(function (a) { return tot(a, k[0]); }) };
      });
      c.setOption(o);
    }
    function pinta(a) {
      var secs = Object.keys(E[a].secciones).map(function (k) { return E[a].secciones[k]; })
        .filter(function (s) { return /^Ministerio/i.test(s.nombre) && s.def > 0; })
        .map(function (s) { return { nombre: s.nombre.replace(/^Ministerio (de |del |para )/, ''), valor: s.orn / s.def * 100, s: s }; })
        .sort(function (x, y) { return y.valor - x.valor; });
      barrasH(h, 'chEjeMin', secs.map(function (s) { return { nombre: s.nombre, valor: s.valor, color: s.valor < 80 ? h.css('--s2') : h.css('--s1') }; }), {
        labelWidth: 280, right: 60, axis: function (v) { return v + ' %'; }, label: function (v) { return h.num(v, 0) + ' %'; },
        tooltip: function (p) { var s = secs[p.dataIndex].s; return '<b>' + h.esc(s.nombre) + '</b><br>Definitivo: ' + h.mio(s.def) + '<br>Gastado: ' + h.mio(s.orn) + '<br>Sin gastar: ' + h.mio(s.def - s.orn) + ' (' + h.num(100 - p.value, 1) + ' %)'; }
      });
      var bajos = secs.slice().reverse().slice(0, 3);
      var sinGastar = secs.reduce(function (t, s) { return t + Math.max(0, s.s.def - s.s.orn); }, 0);
      el('insEje').innerHTML = 'En ' + a + ' los ministerios dejaron sin gastar <b>' + h.mio(sinGastar) + '</b> de su presupuesto definitivo. Los que menos ejecutaron: ' +
        bajos.map(function (s) { return '<b>' + h.esc(s.nombre) + '</b> (' + h.num(s.valor, 0) + ' %)'; }).join(', ') + '. En naranja, los que gastaron menos del 80 %.';
    }
    el('ejeAnio').addEventListener('change', function (ev) { pinta(ev.target.value); });
    pinta(def);
  }

  // ------------------------------------------------------------------ subvenciones
  function subvenciones(B, h) {
    var D = h.D, M = h.M, ag = D.agregados.S13;
    var root = el('subvencionesBody');
    var ult = String(M.ult);
    var d3 = ag.D3PAY[ult], d9 = ag.D9PAY[ult];
    root.innerHTML = '<div class="gp-grid"><div class="gp-card"><h3>Subvenciones y ayudas a la inversión</h3>' +
      '<p class="gp-card__d">Millones de euros de ' + M.anioBase + ', todas las administraciones (consolidado). Subvenciones a la producción: ayudas a empresas por producir o vender (transporte, energía, empleo). Transferencias de capital: ayudas a la inversión, incluidos fondos europeos. El pico de 2012 corresponde a las ayudas a la banca.</p>' +
      '<div class="gp-chart" id="chSubEur" role="img" aria-label="Subvenciones y transferencias de capital"></div>' +
      '<p class="gp-insight">En ' + ult + ' las administraciones dieron <b>' + h.mio(d3) + '</b> en subvenciones a la producción y <b>' + h.mio(d9) + '</b> en ayudas a la inversión: juntas, el ' + h.num((d3 + d9) / ag.TE[ult] * 100, 1) + ' % del gasto público.</p></div>' +
      '<div class="gp-card"><h3>Concesiones registradas en la BDNS</h3>' +
      '<p class="gp-card__d">Número de subvenciones y ayudas concedidas por tipo de administración. La base de datos nacional solo publica las de los últimos cuatro años.</p>' +
      '<div class="gp-chart" id="chSubBdns" role="img" aria-label="Número de concesiones por administración"></div>' +
      '<p class="gp-note">Cuenta registros, no euros: un programa con cientos de miles de beneficiarios individuales (ayudas a particulares, bonos) dispara la cifra de un año, como ocurre desde 2025. El año en curso va hasta la fecha de actualización.</p></div></div>';
    var c = h.chart('chSubEur');
    if (c) {
      var o = h.base();
      o.legend = { top: 0, left: 0, textStyle: { color: h.css('--ink-2'), fontSize: 11 }, itemWidth: 10, itemHeight: 10, icon: 'roundRect' };
      o.grid.top = 36;
      o.tooltip.trigger = 'axis';
      o.tooltip.axisPointer = { type: 'shadow' };
      o.tooltip.valueFormatter = function (v) { return h.mio(v); };
      o.xAxis = h.axisX(M.anios.map(String), { boundaryGap: true });
      o.yAxis = h.axisY(h.compact);
      o.series = [['D3PAY', 'Subvenciones a la producción', '--s1'], ['D9PAY', 'Transferencias de capital', '--s3']].map(function (k) {
        return { name: k[1], type: 'bar', stack: 's', color: h.css(k[2]), data: M.anios.map(function (y) { return h.conv(ag[k[0]][y], y, 'real'); }) };
      });
      o.series[1].itemStyle = { borderRadius: [3, 3, 0, 0] };
      c.setOption(o);
    }
    var cb = h.chart('chSubBdns');
    if (cb) {
      var tipos = ['C', 'A', 'L', 'O'], cols = ['--s1', '--s2', '--s3', '--s7'];
      var anios = Object.keys(B.concesiones.C).sort();
      var ob = h.base();
      ob.legend = { top: 0, left: 0, textStyle: { color: h.css('--ink-2'), fontSize: 11 }, itemWidth: 10, itemHeight: 10, icon: 'roundRect' };
      ob.grid.top = 36;
      ob.tooltip.trigger = 'axis';
      ob.tooltip.axisPointer = { type: 'shadow' };
      ob.tooltip.valueFormatter = function (v) { return h.num(v, 0) + ' concesiones'; };
      ob.xAxis = h.axisX(anios.map(function (a) { return Number(a) === new Date(D.generado).getFullYear() ? a + ' (en curso)' : a; }), { boundaryGap: true });
      ob.yAxis = h.axisY(h.compact);
      ob.series = tipos.map(function (t, i) {
        return { name: B.tipos[t], type: 'bar', stack: 'b', color: h.css(cols[i]), data: anios.map(function (a) { return B.concesiones[t][a]; }) };
      });
      cb.setOption(ob);
    }
  }

  // ------------------------------------------------------------------ comunidades autónomas
  function ccaa(C, h) {
    var anios = Object.keys(C.cofog).sort();
    var ult = anios[anios.length - 1];
    var FUN = h.D.nombres.funciones;
    var st = { anio: ult, fun: 'TOTAL' };
    var root = el('ccaaBody');
    var opts = [['TOTAL', 'Gasto total'], ['GF07', 'Sanidad'], ['GF09', 'Educación'], ['GF10', 'Protección social'], ['GF04', 'Asuntos económicos'], ['GF01', 'Servicios generales']];
    root.innerHTML = '<div class="gp-card"><div class="gp-ctrls">' +
      selAnios('ccaaAnio', anios.slice().reverse(), ult, function (a) { return a + (Number(a) >= new Date(h.D.generado).getFullYear() - 1 ? ' (provisional)' : ''); }) +
      '<label class="gp-lab" for="ccaaFun" style="margin-left:8px">Función</label><select class="gp-select" id="ccaaFun">' +
      opts.map(function (o) { return '<option value="' + o[0] + '">' + o[1] + '</option>'; }).join('') + '</select></div>' +
      '<h3 id="hCcaa"></h3><p class="gp-card__d">Euros por habitante. La línea vertical es la media del conjunto de comunidades.</p>' +
      '<div class="gp-chart" id="chCcaa" style="height:520px" role="img" aria-label="Gasto autonómico por habitante"></div>' +
      '<p class="gp-insight" id="insCcaa"></p>' +
      '<p class="gp-note">Gasto de cada administración autonómica en contabilidad nacional (IGAE), sin el de ayuntamientos ni el del Estado en ese territorio. País Vasco y Navarra tienen régimen foral: recaudan sus impuestos y asumen competencias que en otras comunidades paga el Estado, así que su gasto por habitante no es comparable de forma directa. Ceuta y Melilla no están incluidas.</p>' +
      '<details class="gp-data"><summary>Ver todas las funciones por comunidad</summary><div class="gp-table-wrap" id="tabCcaa"></div></details></div>' +
      '<div class="gp-card"><div class="gp-ctrls"><h3 style="margin:0;flex:1" id="hDeudaCcaa"></h3>' + seg('medDeuda', [['pib', '% del PIB regional'], ['hab', '€ por habitante']], 'pib') + '</div>' +
      '<p class="gp-card__d">Deuda de cada comunidad según el Protocolo de Déficit Excesivo (Banco de España), al cierre del año. Incluye lo que deben al Estado por los mecanismos de liquidez (FLA).</p>' +
      '<div class="gp-chart" id="chDeudaCcaa" style="height:520px" role="img" aria-label="Deuda por comunidad autónoma"></div></div>';
    var cods = Object.keys(C.nombres);
    function pob(cod, a) { var p = C.poblacion[cod] || {}; return p[a] || p[String(Number(a) + 1)] || p[String(Number(a) - 1)]; }
    function pinta() {
      var a = st.anio, f = st.fun;
      var datos = C.cofog[a];
      var filas = cods.map(function (c) { return { cod: c, nombre: C.nombres[c], valor: datos[c][f] * 1e6 / pob(c, a) }; }).sort(function (x, y) { return x.valor - y.valor; });
      var media = cods.reduce(function (t, c) { return t + datos[c][f]; }, 0) * 1e6 / cods.reduce(function (t, c) { return t + pob(c, a); }, 0);
      el('hCcaa').textContent = (f === 'TOTAL' ? 'Gasto total' : FUN[f]) + ' por habitante en ' + a;
      barrasH(h, 'chCcaa', filas.map(function (x) { return { nombre: x.nombre, valor: x.valor, color: x.cod === 'PV' || x.cod === 'NC' ? h.css('--other') : h.css('--s1') }; }), {
        labelWidth: 170, right: 70, axis: function (v) { return h.num(v, 0) + ' €'; }, label: function (v) { return h.num(v, 0) + ' €'; },
        media: media, mediaLabel: 'Media ' + h.num(media, 0) + ' €',
        tooltip: function (p) { var x = filas[p.dataIndex]; return '<b>' + h.esc(x.nombre) + '</b><br>' + h.num(x.valor, 0) + ' € por habitante<br>' + h.mio(datos[x.cod][f]) + ' en total<br>' + h.num((x.valor / media - 1) * 100, 0) + ' % respecto a la media'; }
      });
      var comun = filas.filter(function (x) { return x.cod !== 'PV' && x.cod !== 'NC'; });
      var mx = comun[comun.length - 1], mn = comun[0];
      el('insCcaa').innerHTML = 'Entre las comunidades de régimen común, <b>' + mx.nombre + '</b> es la que más gasta por habitante en ' + (f === 'TOTAL' ? 'total' : FUN[f].toLowerCase()) + ' (' + h.num(mx.valor, 0) + ' €) y <b>' + mn.nombre + '</b> la que menos (' + h.num(mn.valor, 0) + ' €): una diferencia del ' + h.num((mx.valor / mn.valor - 1) * 100, 0) + ' %.';
      var fk = Object.keys(FUN);
      el('tabCcaa').innerHTML = '<table class="gp-table"><thead><tr><th>Comunidad (' + a + ', € por habitante)</th>' + fk.map(function (k) { return '<th>' + FUN[k] + '</th>'; }).join('') + '<th>Total</th></tr></thead><tbody>' +
        filas.slice().reverse().map(function (x) { return '<tr><td>' + x.nombre + '</td>' + fk.concat(['TOTAL']).map(function (k) { return '<td>' + h.num(datos[x.cod][k] * 1e6 / pob(x.cod, a), 0) + '</td>'; }).join('') + '</tr>'; }).join('') + '</tbody></table>';
    }
    function pintaDeuda(med) {
      var dd = C.deuda;
      var ys = Object.keys(dd.anual_pib.ES || {}).sort();
      var a = ys[ys.length - 1];
      el('hDeudaCcaa').textContent = 'Deuda de cada comunidad (cierre de ' + a + ')';
      var filas = cods.filter(function (c) { return dd.anual_pib[c] && dd.anual_pib[c][a] != null; }).map(function (c) {
        return { cod: c, nombre: C.nombres[c], valor: med === 'pib' ? dd.anual_pib[c][a] : dd.anual_mio[c][a] * 1e6 / pob(c, a) };
      }).sort(function (x, y) { return x.valor - y.valor; });
      var media = med === 'pib' ? dd.anual_pib.ES[a] : dd.anual_mio.ES[a] * 1e6 / cods.reduce(function (t, c) { return t + (pob(c, a) || 0); }, 0);
      barrasH(h, 'chDeudaCcaa', filas.map(function (x) { return { nombre: x.nombre, valor: x.valor, color: h.css('--s7') }; }), {
        labelWidth: 170, right: 70, axis: function (v) { return med === 'pib' ? v + ' %' : h.num(v, 0) + ' €'; },
        label: function (v) { return med === 'pib' ? h.num(v, 1) + ' %' : h.num(v, 0) + ' €'; },
        media: media, mediaLabel: 'Conjunto ' + (med === 'pib' ? h.num(media, 1) + ' %' : h.num(media, 0) + ' €'),
        tooltip: function (p) { var x = filas[p.dataIndex]; return '<b>' + h.esc(x.nombre) + '</b><br>' + h.mio(dd.anual_mio[x.cod][a]) + '<br>' + h.num(dd.anual_pib[x.cod][a], 1) + ' % de su PIB<br>' + h.num(dd.anual_mio[x.cod][a] * 1e6 / pob(x.cod, a), 0) + ' € por habitante'; }
      });
    }
    el('ccaaAnio').addEventListener('change', function (ev) { st.anio = ev.target.value; pinta(); });
    el('ccaaFun').addEventListener('change', function (ev) { st.fun = ev.target.value; pinta(); });
    onSeg(root, function (k, v) { pintaDeuda(v); });
    pinta();
    pintaDeuda('pib');
  }

  window.GP_ESPANA = { ministerios: ministerios, ejecucion: ejecucion, subvenciones: subvenciones, ccaa: ccaa };
})();
