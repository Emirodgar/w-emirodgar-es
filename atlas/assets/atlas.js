/* Atlas España · mapas, explorador y comparador. Sin dependencias.
   Datos: /atlas/data/atlas.json (scripts/atlas/build_atlas.py) y geometría /atlas/data/geo.json, geo-prov/NN.json (build_geo_atlas.py). */
(function () {
  'use strict';
  var BASE = '/atlas/data/';
  var cache = {};
  function get(u) { if (!cache[u]) cache[u] = fetch(BASE + u).then(function (r) { if (!r.ok) throw new Error(u + ' ' + r.status); return r.json(); }); return cache[u]; }

  // ------------------------------------------------------------ formato
  var nf0 = new Intl.NumberFormat('es-ES', { maximumFractionDigits: 0 });
  var nf1 = new Intl.NumberFormat('es-ES', { minimumFractionDigits: 1, maximumFractionDigits: 1 });
  function f0(x) { return x == null ? '—' : nf0.format(x); }
  function f1(x) { return x == null ? '—' : nf1.format(x); }
  function sg(x) { return x == null ? '—' : (x > 0 ? '+' : '') + nf1.format(x).replace('-', '−') + ' %'; }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }

  // ------------------------------------------------------------ indicadores
  // i = posición en data.campos; kind: seq (secuencial), div (divergente), cat (partido)
  var IND = {
    dens:  { i: 1, label: 'Densidad', unit: 'hab./km²', kind: 'seq', breaks: [10, 25, 50, 100, 250, 1000], fmt: function (v) { return f1(v) + ' hab./km²'; }, short: f1 },
    pob:   { i: 0, label: 'Población', kind: 'seq', quant: true, fmt: function (v) { return f0(v) + ' hab.'; }, short: f0 },
    var15: { i: 2, label: 'Variación 2015-2025', kind: 'div', breaks: [-15, -7.5, -2, 2, 7.5, 15], fmt: sg, short: sg },
    edad:  { i: 3, label: 'Edad media', kind: 'seq', quant: true, fmt: function (v) { return f1(v) + ' años'; }, short: f1 },
    p65:   { i: 4, label: 'Mayores de 65', kind: 'seq', quant: true, fmt: function (v) { return f1(v) + ' %'; }, short: function (v) { return f1(v) + ' %'; } },
    renta: { i: 6, label: 'Renta por persona', kind: 'seq', quant: true, fmt: function (v) { return f0(v) + ' €'; }, short: function (v) { return f0(v) + ' €'; } },
    gan29: { i: 7, label: 'Más votado 29N', kind: 'cat', fmt: function (v) { return pname(v); }, short: function (v) { return pname(v); } },
    gan23: { i: 8, label: 'Más votado 2023', kind: 'cat', fmt: function (v) { return pname(v); }, short: function (v) { return pname(v); } }
  };
  var ORDER = ['dens', 'pob', 'var15', 'edad', 'p65', 'renta', 'gan29', 'gan23'];
  var DATA = null;
  function pname(p) { return p == null ? '—' : ((DATA && DATA.nombres_partido[p]) || p); }
  function dark() { return document.documentElement.hasAttribute('dark'); }
  var SEQ = ['#cce3fd', '#9dc8f7', '#6aabf1', '#338ced', '#2370cd', '#1757ac', '#0e3d7e'];
  var SEQ_D = ['#0e3d7e', '#1757ac', '#2370cd', '#338ced', '#6aabf1', '#9dc8f7', '#cce3fd'];
  var DIV = ['#b3292a', '#ec4647', '#f59a96', '#e4e2dd', '#9dc8f7', '#338ced', '#1757ac'];
  var DIV_D = ['#f59a96', '#e0605f', '#8c2b2b', '#3a3c40', '#1b4f8f', '#338ced', '#9dc8f7'];

  // valor de un territorio: nivel 'ccaa' | 'prov' | 'mun'
  function val(nivel, code, ind) {
    var k = IND[ind].i;
    if (nivel === 'mun') { var m = DATA.mun[code]; return m ? m[1 + k] : null; }
    var t = DATA[nivel][code]; return t ? t.v[k] : null;
  }
  function name(nivel, code) {
    if (nivel === 'mun') { var m = DATA.mun[code]; return m ? m[0] : null; }
    var t = DATA[nivel][code]; return t ? t.n : null;
  }
  function nice(x) {
    if (!isFinite(x) || x === 0) return x;
    var e = Math.pow(10, Math.floor(Math.log10(Math.abs(x))) - 1);
    return Math.round(x / e) * e;
  }
  function scale(ind, values) {
    var d = IND[ind];
    if (d.kind === 'cat') {
      var cnt = {};
      values.forEach(function (v) { if (v != null) cnt[v] = (cnt[v] || 0) + 1; });
      var cats = Object.keys(cnt).sort(function (a, b) { return cnt[b] - cnt[a]; });
      return { kind: 'cat', cats: cats, cnt: cnt, color: function (v) { return v == null ? null : (DATA.colores[v] || '#a3a7ae'); } };
    }
    var br = d.breaks;
    if (d.quant) {
      var xs = values.filter(function (v) { return v != null; }).sort(function (a, b) { return a - b; });
      br = [];
      for (var q = 1; q < 7; q++) { var b = nice(xs[Math.min(xs.length - 1, Math.floor(xs.length * q / 7))]); if (!br.length || b > br[br.length - 1]) br.push(b); }
    }
    var ramp = d.kind === 'div' ? (dark() ? DIV_D : DIV) : (dark() ? SEQ_D : SEQ);
    if (br.length < 6) ramp = ramp.slice(ramp.length - br.length - 1);
    return { kind: d.kind, breaks: br, ramp: ramp, color: function (v) {
      if (v == null) return null;
      var i = 0; while (i < br.length && v >= br[i]) i++; return ramp[i];
    } };
  }
  function legendHTML(ind, sc) {
    var d = IND[ind];
    if (sc.kind === 'cat') {
      return '<div class="at-legend cat" aria-label="Leyenda">' + sc.cats.map(function (c) {
        return '<span class="sw"><i style="background:' + sc.color(c) + '"></i>' + esc(pname(c)) + ' <span class="k">(' + f0(sc.cnt[c]) + ')</span></span>';
      }).join('') + '<span class="sw nd"><i></i>Sin dato</span></div>';
    }
    var lab = function (b) {
      if (ind === 'var15') return (b > 0 ? '+' : '') + nf1.format(b).replace('-', '−');
      return Number.isInteger(b) ? f0(b) : f1(b);
    };
    var UNIT = { dens: 'hab./km²', pob: 'habitantes', var15: '%', edad: 'años', p65: '% de la población', renta: '€ al año' };
    var out = sc.ramp.map(function (c, i) {
      var t = i === 0 ? '< ' + lab(sc.breaks[0]) : (i === sc.ramp.length - 1 ? '≥ ' + lab(sc.breaks[i - 1]) : lab(sc.breaks[i - 1]));
      return '<span class="sw"><i style="background:' + c + '"></i><span>' + t + '</span></span>';
    }).join('');
    return '<div class="at-legend" aria-label="Leyenda: ' + esc(d.label) + '"><span class="ttl">' + esc(d.label) + ' (' + UNIT[ind] + ')</span><div class="row">' + out + '</div><span class="sw nd" style="margin-left:12px;min-width:56px"><i></i><span>Sin dato</span></span></div>';
  }

  // ------------------------------------------------------------ geometría
  function bbox(paths) {
    var x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    paths.forEach(function (d) {
      var t = d.match(/[Mlz]|-?\d+/g) || [], x = 0, y = 0, mode = '', k = 0;
      for (var i = 0; i < t.length; i++) {
        var s = t[i];
        if (s === 'M' || s === 'l' || s === 'z') { mode = s; k = 0; continue; }
        var n = +s;
        if (k % 2 === 0) { if (mode === 'M') x = n; else x += n; } else { if (mode === 'M') y = n; else y += n;
          if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
        k++;
      }
    });
    return [x0, y0, x1, y1];
  }
  var NS = 'http://www.w3.org/2000/svg';
  function svgEl(tag, attrs) { var e = document.createElementNS(NS, tag); for (var k in attrs) e.setAttribute(k, attrs[k]); return e; }

  // Dibuja un mapa. opts: {box, viewBox, layers:[{nivel, paths:{code:d}}], borders:{code:d}, inset:[x,y,w,h], onClick, label}
  function AtlasMap(opts) {
    var self = this;
    var svg = svgEl('svg', { viewBox: opts.viewBox, class: 'at-svg' + (opts.inset ? ' nac' : ''), role: 'img', 'aria-label': opts.label || 'Mapa' });
    if (opts.inset) svg.appendChild(svgEl('rect', { class: 'inset', x: opts.inset[0], y: opts.inset[1], width: opts.inset[2], height: opts.inset[3], rx: 40 }));
    this.groups = {};
    opts.layers.forEach(function (L) {
      var g = svgEl('g', { class: 'lay-' + L.nivel }); g.style.display = 'none';
      var frag = document.createDocumentFragment();
      Object.keys(L.paths).forEach(function (c) { if (!L.paths[c]) return; var p = svgEl('path', { d: L.paths[c] }); p.dataset.c = c; frag.appendChild(p); });
      g.appendChild(frag); svg.appendChild(g); self.groups[L.nivel] = g;
    });
    if (opts.borders) {
      var gb = svgEl('g', { class: 'lay-border' }); gb.style.display = 'none';
      Object.keys(opts.borders).forEach(function (c) { gb.appendChild(svgEl('path', { d: opts.borders[c] })); });
      svg.appendChild(gb); this.border = gb;
    }
    opts.box.innerHTML = ''; opts.box.appendChild(svg);
    var tip = document.createElement('div'); tip.className = 'at-tip'; tip.hidden = true; tip.setAttribute('role', 'status'); opts.box.appendChild(tip);
    this.svg = svg; this.tip = tip; this.box = opts.box; this.nivel = null; this.ind = null; this.opts = opts;
    var hov = null;
    svg.addEventListener('pointermove', function (e) {
      var p = e.target.closest && e.target.closest('path'); if (!p || !p.dataset.c) { self.hideTip(); if (hov) hov.classList.remove('hov'); hov = null; return; }
      if (hov !== p) { if (hov) hov.classList.remove('hov'); hov = p; p.classList.add('hov'); p.parentNode.appendChild(p); }
      self.showTip(p.dataset.c, e);
    });
    svg.addEventListener('pointerleave', function () { self.hideTip(); if (hov) hov.classList.remove('hov'); hov = null; });
    svg.addEventListener('click', function (e) {
      var p = e.target.closest && e.target.closest('path'); if (p && p.dataset.c && opts.onClick) opts.onClick(self.nivel, p.dataset.c);
    });
  }
  AtlasMap.prototype.show = function (nivel, ind) {
    var self = this; this.nivel = nivel; this.ind = ind;
    Object.keys(this.groups).forEach(function (k) { self.groups[k].style.display = k === nivel ? '' : 'none'; });
    if (this.border) this.border.style.display = nivel === 'mun' ? '' : 'none';
    var g = this.groups[nivel], paths = g.querySelectorAll('path'), vals = [];
    paths.forEach(function (p) { vals.push(val(nivel, p.dataset.c, ind)); });
    var sc = scale(ind, vals); this.sc = sc;
    var nd = getComputedStyle(this.box).getPropertyValue('--nodata').trim() || '#dcdad5';
    paths.forEach(function (p, i) { p.setAttribute('fill', sc.color(vals[i]) || nd); });
    return sc;
  };
  AtlasMap.prototype.select = function (code) {
    var g = this.groups[this.nivel]; if (!g) return;
    g.querySelectorAll('path.sel').forEach(function (p) { p.classList.remove('sel'); });
    if (!code) return;
    var p = g.querySelector('path[data-c="' + code + '"]'); if (p) { p.classList.add('sel'); g.appendChild(p); }
  };
  AtlasMap.prototype.showTip = function (code, e) {
    var n = name(this.nivel, code);
    var html = '<strong>' + esc(n || 'Sin datos') + '</strong>';
    if (n) {
      if (this.nivel === 'mun') { var pv = DATA.prov[code.slice(0, 2)]; if (pv) html += '<span class="k">' + esc(pv.n) + '</span><br>'; }
      var v = val(this.nivel, code, this.ind);
      html += '<span class="k">' + esc(IND[this.ind].label) + ':</span> ' + esc(IND[this.ind].fmt(v));
      if (this.ind === 'gan29' && this.nivel === 'mun' && DATA.mun[code][10] != null) html += ' (' + f1(DATA.mun[code][10]) + ' %)';
      if (this.ind !== 'pob') html += '<br><span class="k">Población:</span> ' + f0(val(this.nivel, code, 'pob'));
    }
    this.tip.innerHTML = html; this.tip.hidden = false;
    var r = this.box.getBoundingClientRect(), x = e.clientX - r.left + 14, y = e.clientY - r.top + 14;
    if (x + 240 > r.width) x = e.clientX - r.left - 250;
    if (y + 110 > r.height) y = e.clientY - r.top - 110;
    this.tip.style.left = Math.max(4, x) + 'px'; this.tip.style.top = Math.max(4, y) + 'px';
  };
  AtlasMap.prototype.hideTip = function () { this.tip.hidden = true; };

  function seg(container, items, current, onChange, label) {
    container.innerHTML = '<span class="at-ctl-lbl">' + esc(label) + '</span><div class="at-seg" role="group" aria-label="' + esc(label) + '">' +
      items.map(function (it) { return '<button type="button" data-v="' + it[0] + '" aria-pressed="' + (it[0] === current) + '">' + esc(it[1]) + '</button>'; }).join('') + '</div>';
    container.addEventListener('click', function (e) {
      var b = e.target.closest('button[data-v]'); if (!b) return;
      container.querySelectorAll('button').forEach(function (x) { x.setAttribute('aria-pressed', x === b); });
      onChange(b.dataset.v);
    });
  }
  function onTheme(fn) { new MutationObserver(fn).observe(document.documentElement, { attributes: true, attributeFilter: ['dark'] }); }

  // ------------------------------------------------------------ mapa de una ficha
  function fichaMap(box) {
    var nivel = box.dataset.atlasMap, code = box.dataset.code, ind = box.dataset.ind || 'dens';
    var geoP = nivel === 'prov' ? get('geo-prov/' + code + '.json') : get('geo.json');
    Promise.all([get('atlas.json'), geoP]).then(function (r) {
      DATA = r[0]; var geo = r[1], paths, vb, borders = null;
      if (nivel === 'prov') { paths = geo.mun; vb = geo.viewBox; }
      else {
        var provs = DATA.ccaa[code].provs; paths = {};
        Object.keys(geo.mun).forEach(function (c) { if (provs.indexOf(c.slice(0, 2)) >= 0) paths[c] = geo.mun[c]; });
        borders = {}; provs.forEach(function (p) { borders[p] = geo.prov[p]; });
        var b = bbox(Object.keys(borders).map(function (k) { return borders[k]; })), m = (b[2] - b[0]) * .03;
        vb = [b[0] - m, b[1] - m, b[2] - b[0] + 2 * m, b[3] - b[1] + 2 * m].map(Math.round).join(' ');
      }
      var wrap = document.createElement('div');
      var ctl = document.createElement('div'); ctl.className = 'at-controls';
      var mapEl = document.createElement('div'); mapEl.className = 'at-mapbox'; mapEl.style.border = '0'; mapEl.style.padding = '0';
      var leg = document.createElement('div');
      box.innerHTML = ''; box.appendChild(ctl); box.appendChild(mapEl); box.appendChild(leg);
      var M = new AtlasMap({ box: mapEl, viewBox: vb, layers: [{ nivel: 'mun', paths: paths }], borders: borders, label: 'Mapa municipal' });
      var draw = function () { var sc = M.show('mun', ind); leg.innerHTML = legendHTML(ind, sc); };
      seg(ctl, [['dens', 'Densidad'], ['pob', 'Población'], ['var15', 'Variación 2015-2025'], ['edad', 'Edad media'], ['renta', 'Renta'], ['gan29', 'Más votado 29N']],
        ind, function (v) { ind = v; draw(); }, 'Indicador');
      draw(); onTheme(draw);
    }).catch(function (e) { box.innerHTML = '<p class="at-note">No se ha podido cargar el mapa (' + esc(e.message) + ').</p>'; });
  }

  // ------------------------------------------------------------ explorador
  function explorer(root) {
    var q = new URLSearchParams(location.search);
    var nivel = ['ccaa', 'prov', 'mun'].indexOf(q.get('nivel')) >= 0 ? q.get('nivel') : 'prov';
    var ind = IND[q.get('ind')] ? q.get('ind') : 'dens';
    var sel = null, M;
    var $ = function (s) { return root.querySelector(s); };
    Promise.all([get('atlas.json'), get('geo.json')]).then(function (r) {
      DATA = r[0]; var geo = r[1];
      var ccaa = {}; Object.keys(geo.ccaa).forEach(function (c) { if (DATA.ccaa[c]) ccaa[c] = geo.ccaa[c]; });
      M = new AtlasMap({ box: $('#at-map'), viewBox: geo.viewBox, inset: geo.canarias, label: 'Mapa de España',
        layers: [{ nivel: 'ccaa', paths: ccaa }, { nivel: 'prov', paths: geo.prov }, { nivel: 'mun', paths: geo.mun }], borders: geo.prov,
        onClick: function (n, c) { if (n === 'mun') pick(c); else location.href = '/atlas/' + DATA[n][c].slug + '/'; } });
      seg($('#at-nivel'), [['ccaa', 'Comunidades'], ['prov', 'Provincias'], ['mun', 'Municipios']], nivel, function (v) { nivel = v; sel = null; draw(); }, 'Nivel');
      seg($('#at-ind'), ORDER.map(function (k) { return [k, IND[k].label]; }), ind, function (v) { ind = v; draw(); }, 'Indicador');
      $('#at-search').addEventListener('change', function () {
        var t = this.value.trim().toLowerCase(), hit = null;
        var keys = nivel === 'mun' ? Object.keys(DATA.mun) : Object.keys(DATA[nivel]);
        for (var i = 0; i < keys.length && !hit; i++) { var n = name(nivel, keys[i]); if (n && n.toLowerCase() === t) hit = keys[i]; }
        for (i = 0; i < keys.length && !hit; i++) { n = name(nivel, keys[i]); if (n && n.toLowerCase().indexOf(t) === 0) hit = keys[i]; }
        if (hit) pick(hit);
      });
      $('#at-tabla-btn').addEventListener('click', function () {
        var t = $('#at-tabla'), open = t.hidden; t.hidden = !open; this.setAttribute('aria-expanded', open); if (open) tabla();
      });
      draw(); onTheme(draw);
    }).catch(function (e) { $('#at-map').innerHTML = '<p class="at-note">No se han podido cargar los datos (' + esc(e.message) + ').</p>'; });

    function codes() { return nivel === 'mun' ? Object.keys(DATA.mun) : Object.keys(DATA[nivel]); }
    function draw() {
      var sc = M.show(nivel, ind); M.select(sel);
      $('#at-legend').innerHTML = legendHTML(ind, sc);
      var u = new URL(location.href); u.searchParams.set('nivel', nivel); u.searchParams.set('ind', ind); history.replaceState(null, '', u);
      $('#at-search').placeholder = 'Buscar ' + { ccaa: 'comunidad', prov: 'provincia', mun: 'municipio' }[nivel] + '…';
      var dl = $('#at-names'); dl.innerHTML = codes().map(function (c) { return '<option value="' + esc(name(nivel, c)) + '">'; }).join('');
      rank(sc); info(); if (!$('#at-tabla').hidden) tabla();
    }
    function rank(sc) {
      var box = $('#at-rank'), d = IND[ind], lvl = { ccaa: 'comunidades', prov: 'provincias', mun: 'municipios' }[nivel];
      if (d.kind === 'cat') {
        var pob = {};
        codes().forEach(function (c) { var v = val(nivel, c, ind); if (v != null) pob[v] = (pob[v] || 0) + (val(nivel, c, 'pob') || 0); });
        box.innerHTML = '<h2>' + esc(d.label) + '</h2><p class="at-note">' + (ind === 'gan29' ? 'Datos provisionales. ' : '') + 'Número de ' + lvl + ' donde cada partido fue el más votado y población que suman.</p><ol class="at-rank">' +
          sc.cats.map(function (c, i) { return '<li><span class="p">' + (i + 1) + '</span><span>' + esc(pname(c)) + '</span><span>' + f0(sc.cnt[c]) + ' · ' + f0(pob[c]) + ' hab.</span></li>'; }).join('') + '</ol>';
        return;
      }
      var xs = codes().filter(function (c) { return val(nivel, c, ind) != null; }).sort(function (a, b) { return val(nivel, b, ind) - val(nivel, a, ind); });
      var li = function (c, i) { return '<li><span class="p">' + (i + 1) + '</span><button type="button" data-c="' + c + '">' + esc(name(nivel, c)) + '</button><span>' + esc(d.short(val(nivel, c, ind))) + '</span></li>'; };
      var top = xs.slice(0, 10).map(li).join(''), n = xs.length;
      var bot = n > 15 ? '<li class="gap">…</li>' + xs.slice(n - 5).map(function (c, j) { return li(c, n - 5 + j); }).join('') : xs.slice(10).map(function (c, j) { return li(c, 10 + j); }).join('');
      var e = DATA.esp[d.i];
      box.innerHTML = '<h2>' + esc(d.label) + (d.unit ? ' <small>(' + d.unit + ')</small>' : '') + '</h2><p class="at-note">' + f0(n) + ' ' + lvl + ' con dato. España: ' + esc(d.short(e)) + '.</p><ol class="at-rank">' + top + bot + '</ol>';
      box.querySelectorAll('button[data-c]').forEach(function (b) { b.addEventListener('click', function () { pick(b.dataset.c); }); });
    }
    function pick(c) { sel = c; M.select(c); info(); }
    function info() {
      var box = $('#at-info');
      if (!sel || !name(nivel, sel)) { box.innerHTML = '<p class="at-note">Pulsa un territorio en el mapa o en la lista para ver sus datos.</p>'; return; }
      var rows = ['pob', 'dens', 'var15', 'edad', 'p65', 'renta', 'gan29', 'gan23'].map(function (k) {
        return '<dt>' + esc(IND[k].label) + '</dt><dd>' + esc(IND[k].fmt(val(nivel, sel, k))) + '</dd>';
      }).join('');
      var sub = '', link = '';
      if (nivel === 'mun') {
        var pv = DATA.prov[sel.slice(0, 2)];
        sub = pv ? '<span class="at-note">' + esc(pv.n) + '</span>' : '';
        link = pv ? '<p class="at-more"><a href="/atlas/' + pv.slug + '/">Ficha de ' + esc(pv.n) + ' →</a></p>' : '';
      } else link = '<p class="at-more"><a href="/atlas/' + DATA[nivel][sel].slug + '/">Ver la ficha completa →</a></p>';
      box.innerHTML = '<strong>' + esc(name(nivel, sel)) + '</strong> ' + sub + '<dl>' + rows + '</dl>' + link;
    }
    var sortK = null, sortDir = -1;
    function tabla() {
      var t = $('#at-tabla'), cols = ['pob', 'dens', 'var15', 'edad', 'p65', 'renta', 'gan29'];
      var k = sortK || ind, xs = codes().filter(function (c) { return name(nivel, c); });
      xs.sort(function (a, b) {
        var va = val(nivel, a, k), vb = val(nivel, b, k);
        if (va == null) return 1; if (vb == null) return -1;
        return (typeof va === 'string' ? va.localeCompare(vb) : va - vb) * sortDir;
      });
      var lim = nivel === 'mun' ? 300 : xs.length;
      var th = '<th scope="col">' + { ccaa: 'Comunidad', prov: 'Provincia', mun: 'Municipio' }[nivel] + '</th>' + cols.map(function (c) {
        var s = c === k ? (sortDir < 0 ? 'descending' : 'ascending') : 'none';
        return '<th scope="col" class="num" aria-sort="' + s + '"><button type="button" data-k="' + c + '">' + esc(IND[c].label) + (c === k ? (sortDir < 0 ? ' ↓' : ' ↑') : '') + '</button></th>';
      }).join('');
      var tr = xs.slice(0, lim).map(function (c) {
        return '<tr' + (c === sel ? ' class="is-sel"' : '') + '><td>' + esc(name(nivel, c)) + (nivel === 'mun' && DATA.prov[c.slice(0, 2)] ? ' <span class="at-note">' + esc(DATA.prov[c.slice(0, 2)].n) + '</span>' : '') + '</td>' +
          cols.map(function (cc) { return '<td class="num">' + esc(IND[cc].short(val(nivel, c, cc))) + '</td>'; }).join('') + '</tr>';
      }).join('');
      t.innerHTML = '<div class="at-table-wrap"><table class="at-table at-compact"><thead><tr>' + th + '</tr></thead><tbody>' + tr + '</tbody></table></div>' +
        (xs.length > lim ? '<p class="at-note">Se muestran los ' + lim + ' primeros de ' + f0(xs.length) + ' municipios según el orden elegido. Usa el buscador para encontrar uno concreto, o descarga los datos completos.</p>' : '');
      t.querySelectorAll('button[data-k]').forEach(function (b) { b.addEventListener('click', function () { if (sortK === b.dataset.k || (!sortK && ind === b.dataset.k)) sortDir = -sortDir; else { sortK = b.dataset.k; sortDir = -1; } tabla(); }); });
    }
  }

  // ------------------------------------------------------------ comparador
  function comparador(root) {
    var $ = function (s) { return root.querySelector(s); };
    get('atlas.json').then(function (d) {
      DATA = d;
      var opts = function () {
        var g = function (lbl, nivel, pre) {
          return '<optgroup label="' + lbl + '">' + Object.keys(DATA[nivel]).sort(function (a, b) { return DATA[nivel][a].n.localeCompare(DATA[nivel][b].n, 'es'); })
            .map(function (c) { return '<option value="' + pre + c + '">' + esc(DATA[nivel][c].n) + '</option>'; }).join('') + '</optgroup>';
        };
        return g('Comunidades y ciudades autónomas', 'ccaa', 'c') + g('Provincias', 'prov', 'p');
      };
      var q = new URLSearchParams(location.search);
      $('#at-a').innerHTML = opts(); $('#at-b').innerHTML = opts();
      $('#at-a').value = q.get('a') || 'p37'; $('#at-b').value = q.get('b') || ($('#at-a').value[0] === 'c' ? 'c13' : 'p47');
      if (!$('#at-b').value) $('#at-b').value = 'p47';
      var run = function () {
        var a = $('#at-a').value, b = $('#at-b').value;
        var u = new URL(location.href); u.searchParams.set('a', a); u.searchParams.set('b', b); history.replaceState(null, '', u);
        var T = function (s) { var nv = s[0] === 'c' ? 'ccaa' : 'prov'; return { nivel: nv, code: s.slice(1), t: DATA[nv][s.slice(1)] }; };
        var A = T(a), B = T(b);
        if (!A.t || !B.t) return;
        var rows = ['pob', 'dens', 'var15', 'edad', 'p65', 'renta', 'gan29', 'gan23'].map(function (k) {
          var va = val(A.nivel, A.code, k), vb = val(B.nivel, B.code, k), ve = DATA.esp[IND[k].i], dif = '';
          if (typeof va === 'number' && typeof vb === 'number') {
            dif = (k === 'var15' || k === 'p65' || k === 'edad') ? (va - vb > 0 ? '+' : '') + nf1.format(va - vb).replace('-', '−') + (k === 'edad' ? ' años' : ' p.') : (vb ? sg((va / vb - 1) * 100) : '—');
          }
          return '<tr><th scope="row">' + esc(IND[k].label) + '</th><td class="num">' + esc(IND[k].fmt(va)) + '</td><td class="num">' + esc(IND[k].fmt(vb)) + '</td><td class="num">' + esc(dif || '—') + '</td><td class="num">' + esc(IND[k].fmt(ve)) + '</td></tr>';
        }).join('');
        $('#at-res').innerHTML = '<div class="at-table-wrap"><table class="at-table at-cmp"><thead><tr><th scope="col">Indicador</th><th scope="col" class="num"><a href="/atlas/' + A.t.slug + '/">' + esc(A.t.n) + '</a></th><th scope="col" class="num"><a href="/atlas/' + B.t.slug + '/">' + esc(B.t.n) + '</a></th><th scope="col" class="num">Diferencia</th><th scope="col" class="num">España</th></tr></thead><tbody>' + rows + '</tbody></table></div>' +
          '<p class="at-note">La diferencia se expresa en porcentaje sobre el segundo territorio, salvo la edad (años) y los porcentajes (puntos). El voto del 29N es provisional.</p>';
      };
      $('#at-a').addEventListener('change', run); $('#at-b').addEventListener('change', run);
      $('#at-swap').addEventListener('click', function () { var x = $('#at-a').value; $('#at-a').value = $('#at-b').value; $('#at-b').value = x; run(); });
      run();
    }).catch(function (e) { $('#at-res').innerHTML = '<p class="at-note">No se han podido cargar los datos (' + esc(e.message) + ').</p>'; });
  }

  function init() {
    document.querySelectorAll('[data-atlas-map]').forEach(fichaMap);
    var ex = document.getElementById('at-explorer'); if (ex) explorer(ex);
    var cp = document.getElementById('at-comparar'); if (cp) comparador(cp);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
