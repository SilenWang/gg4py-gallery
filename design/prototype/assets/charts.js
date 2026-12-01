/* A tiny grammar-of-graphics renderer: real SVG plots, no image dependencies. */
(function () {
  'use strict';

  function t(key, vars) {
    return window.GG4PY_I18N ? window.GG4PY_I18N.t(key, vars) : key;
  }

  var NS = 'http://www.w3.org/2000/svg';
  var CARD = { w: 360, h: 272 };
  var DETAIL = { w: 680, h: 450 };

  function el(tag, attrs, parent) {
    var node = document.createElementNS(NS, tag);
    if (attrs) {
      for (var k in attrs) {
        if (attrs[k] === undefined || attrs[k] === null) continue;
        node.setAttribute(k, attrs[k]);
      }
    }
    if (parent) parent.appendChild(node);
    return node;
  }

  function label(parent, x, y, str, cls, anchor) {
    var t = el('text', { x: x, y: y, class: cls, 'text-anchor': anchor || 'middle' }, parent);
    t.textContent = str;
    return t;
  }

  function niceStep(raw) {
    if (!(raw > 0)) return 1;
    var p = Math.pow(10, Math.floor(Math.log10(raw)));
    var n = raw / p;
    var m = n <= 1 ? 1 : n <= 2 ? 2 : n <= 2.5 ? 2.5 : n <= 5 ? 5 : 10;
    return m * p;
  }

  function tickVals(d0, d1, count) {
    var step = niceStep((d1 - d0) / Math.max(2, count));
    var start = Math.ceil(d0 / step) * step;
    var out = [];
    var guard = 0;
    for (var v = start; v <= d1 + 1e-9 && guard < 40; v += step) {
      out.push(Math.round(v / step) * step);
      guard++;
    }
    if (out.length < 2) out = [d0, d1];
    return out;
  }

  function extent(values, pad) {
    var mn = Infinity, mx = -Infinity;
    for (var i = 0; i < values.length; i++) {
      var v = values[i];
      if (v < mn) mn = v;
      if (v > mx) mx = v;
    }
    if (!isFinite(mn) || !isFinite(mx)) { mn = 0; mx = 1; }
    if (mn === mx) { mn -= 1; mx += 1; }
    var p = (mx - mn) * (pad || 0);
    return [mn - p, mx + p];
  }

  function scale(d0, d1, r0, r1) {
    var k = (r1 - r0) / (d1 - d0 || 1);
    return function (v) { return r0 + (v - d0) * k; };
  }

  function fmtAuto(v) {
    var a = Math.abs(v);
    if (a >= 10000) return Math.round(v).toLocaleString('en-US');
    if (a >= 100) return String(Math.round(v));
    if (a >= 1) return String(Math.round(v * 10) / 10);
    return String(Math.round(v * 100) / 100);
  }

  function frame(w, h, mode) {
    var m = mode === 'detail'
      ? { t: 26, r: 22, b: 46, l: 60 }
      : { t: 16, r: 14, b: 34, l: 44 };
    return { x0: m.l, x1: w - m.r, y0: m.t, y1: h - m.b, m: m };
  }

  function axisTitles(g, box, spec, mode) {
    if (mode !== 'detail') return;
    var cx = (box.x0 + box.x1) / 2;
    var cy = (box.y0 + box.y1) / 2;
    if (spec.xLabel) label(g, cx, box.y1 + 38, spec.xLabel, 'axis-title', 'middle');
    if (spec.yLabel) {
      var t = el('text', {
        x: 0, y: 0, class: 'axis-title', 'text-anchor': 'middle',
        transform: 'translate(15 ' + cy + ') rotate(-90)'
      }, g);
      t.textContent = spec.yLabel;
    }
  }

  function drawYGrid(g, box, ys, ticks) {
    ticks.forEach(function (v) {
      el('line', { x1: box.x0, x2: box.x1, y1: ys(v), y2: ys(v), class: 'grid' }, g);
    });
  }

  function drawYLabels(g, box, ys, ticks) {
    ticks.forEach(function (v) {
      label(g, box.x0 - 8, ys(v) + 3.5, fmtAuto(v), 'tick', 'end');
    });
  }

  function drawXLabels(g, box, xs, ticks, fmt) {
    ticks.forEach(function (v) {
      label(g, xs(v), box.y1 + 16, fmt ? fmt(v) : fmtAuto(v), 'tick', 'middle');
    });
  }

  function baseAxes(g, box, spec, mode, xs, ys, xt, yt, xfmt) {
    drawYGrid(g, box, ys, yt);
    el('line', { x1: box.x0, x2: box.x1, y1: box.y1, y2: box.y1, class: 'axis' }, g);
    drawYLabels(g, box, ys, yt);
    drawXLabels(g, box, xs, xt, xfmt);
    axisTitles(g, box, spec, mode);
  }

  /* ---------- geoms ---------- */

  function renderScatter(g, box, spec, mode) {
    var xs = extent(spec.rows.map(function (d) { return d[spec.x]; }), 0.04);
    var ys = extent(spec.rows.map(function (d) { return d[spec.y]; }), 0.07);
    var x = scale(xs[0], xs[1], box.x0, box.x1);
    var y = scale(ys[0], ys[1], box.y1, box.y0);
    var xt = tickVals(xs[0], xs[1], mode === 'detail' ? 6 : 4);
    var yt = tickVals(ys[0], ys[1], mode === 'detail' ? 6 : 4);

    baseAxes(g, box, spec, mode, x, y, xt, yt);

    var byKey = {};
    (spec.groups || []).forEach(function (gr) { byKey[gr.key] = gr; });

    spec.rows.forEach(function (d) {
      var grp = byKey[d[spec.colorField]] || { label: '', cls: 'g1' };
      var cx = x(d[spec.x]);
      var cy = y(d[spec.y]);
      var dot = el('circle', {
        cx: cx.toFixed(1), cy: cy.toFixed(1),
        r: mode === 'detail' ? 3.7 : 2.9,
        class: 'mark ' + grp.cls
      }, g);
      var tip = el('title', {}, dot);
      tip.textContent = grp.label + ' · ' + fmtAuto(d[spec.x]) + ' / ' + fmtAuto(d[spec.y]);
    });
  }

  function renderSmooth(g, box, spec, mode) {
    var pts = spec.points.slice().sort(function (a, b) { return a[0] - b[0]; });
    var xs = extent(pts.map(function (p) { return p[0]; }), 0.04);
    var ys = extent(pts.map(function (p) { return p[1]; }), 0.1);
    var x = scale(xs[0], xs[1], box.x0, box.x1);
    var y = scale(ys[0], ys[1], box.y1, box.y0);
    var xt = tickVals(xs[0], xs[1], mode === 'detail' ? 6 : 4);
    var yt = tickVals(ys[0], ys[1], mode === 'detail' ? 6 : 4);

    baseAxes(g, box, spec, mode, x, y, xt, yt);

    pts.forEach(function (p) {
      el('circle', {
        cx: x(p[0]).toFixed(1), cy: y(p[1]).toFixed(1),
        r: mode === 'detail' ? 3.1 : 2.5, class: 'muted mark'
      }, g);
    });

    var half = 3;
    var trend = [];
    for (var i = 0; i < pts.length; i++) {
      var lo = Math.max(0, i - half);
      var hi = Math.min(pts.length, i + half + 1);
      var sum = 0;
      for (var j = lo; j < hi; j++) sum += pts[j][1];
      trend.push([pts[i][0], sum / (hi - lo)]);
    }

    var d = trend.map(function (p, idx) {
      return (idx ? 'L' : 'M') + x(p[0]).toFixed(1) + ' ' + y(p[1]).toFixed(1);
    }).join(' ');

    el('path', { d: d, class: 'line line-g1', style: 'stroke-width:' + (mode === 'detail' ? 2.6 : 2.1) }, g);
  }

  function renderLine(g, box, spec, mode) {
    var pts = spec.points;
    var xs = extent(pts.map(function (p) { return p[0]; }), 0.015);
    var ys = extent(pts.map(function (p) { return p[1]; }), 0.12);
    var x = scale(xs[0], xs[1], box.x0, box.x1);
    var y = scale(ys[0], ys[1], box.y1, box.y0);
    var xt = tickVals(xs[0], xs[1], mode === 'detail' ? 6 : 4);
    var yt = tickVals(ys[0], ys[1], mode === 'detail' ? 6 : 4);

    baseAxes(g, box, spec, mode, x, y, xt, yt, yearFmt(spec));

    var d = pts.map(function (p, i) {
      return (i ? 'L' : 'M') + x(p[0]).toFixed(1) + ' ' + y(p[1]).toFixed(1);
    }).join(' ');

    el('path', { d: d, class: 'line line-' + spec.cls }, g);

    var r = mode === 'detail' ? 2.6 : 2;
    pts.forEach(function (p) {
      el('circle', {
        cx: x(p[0]).toFixed(1), cy: y(p[1]).toFixed(1), r: r,
        class: 'mark dot-' + spec.cls
      }, g);
    });
  }

  function renderArea(g, box, spec, mode) {
    var pts = spec.points;
    var xs = extent(pts.map(function (p) { return p[0]; }), 0.015);
    var top = Math.max.apply(null, pts.map(function (p) { return p[1]; }));
    var x = scale(xs[0], xs[1], box.x0, box.x1);
    var y = scale(0, top * 1.14, box.y1, box.y0);
    var xt = tickVals(xs[0], xs[1], mode === 'detail' ? 6 : 4);
    var yt = tickVals(0, top * 1.14, mode === 'detail' ? 5 : 4);

    baseAxes(g, box, spec, mode, x, y, xt, yt, yearFmt(spec));

    var line = pts.map(function (p, i) {
      return (i ? 'L' : 'M') + x(p[0]).toFixed(1) + ' ' + y(p[1]).toFixed(1);
    }).join(' ');
    var area = line +
      ' L' + x(pts[pts.length - 1][0]).toFixed(1) + ' ' + box.y1.toFixed(1) +
      ' L' + x(pts[0][0]).toFixed(1) + ' ' + box.y1.toFixed(1) + ' Z';

    el('path', { d: area, class: 'area-' + spec.cls, stroke: 'none' }, g);
    el('path', { d: line, class: 'line line-' + spec.cls }, g);
  }

  function yearFmt(spec) {
    if (!spec.xYear) return null;
    return function (v) { return String(Math.round(v)); };
  }

  function renderBar(g, box, spec, mode) {
    var items = spec.items;
    var top = Math.max.apply(null, items.map(function (d) { return d.value; }));
    var y = scale(0, top * 1.16, box.y1, box.y0);
    var yt = tickVals(0, top * 1.16, mode === 'detail' ? 5 : 4);
    var band = (box.x1 - box.x0) / items.length;
    var bw = Math.min(band * 0.5, mode === 'detail' ? 74 : 52);

    drawYGrid(g, box, y, yt);
    el('line', { x1: box.x0, x2: box.x1, y1: box.y1, y2: box.y1, class: 'axis' }, g);
    drawYLabels(g, box, y, yt);
    axisTitles(g, box, spec, mode);

    items.forEach(function (item, i) {
      var cx = box.x0 + band * (i + 0.5);
      var barTop = y(item.value);
      var rect = el('rect', {
        x: (cx - bw / 2).toFixed(1),
        y: barTop.toFixed(1),
        width: bw.toFixed(1),
        height: (box.y1 - barTop).toFixed(1),
        rx: 2,
        class: 'bar ' + item.cls
      }, g);
      var tip = el('title', {}, rect);
      tip.textContent = item.label + ' · ' + item.value;

      label(g, cx, barTop - 7, fmtAuto(item.value), 'val', 'middle');
      label(g, cx, box.y1 + 16, item.label, 'tick', 'middle');
    });
  }

  function renderHist(g, box, spec, mode) {
    var values = spec.values;
    var mn = Math.min.apply(null, values);
    var mx = Math.max.apply(null, values);
    var bins = spec.bins || 12;
    var step = (mx - mn) / bins;
    var counts = new Array(bins).fill(0);

    values.forEach(function (v) {
      var idx = Math.min(bins - 1, Math.max(0, Math.floor((v - mn) / step)));
      counts[idx]++;
    });

    var maxCount = Math.max.apply(null, counts);
    var x = scale(mn, mx, box.x0, box.x1);
    var y = scale(0, maxCount * 1.18, box.y1, box.y0);
    var xt = tickVals(mn, mx, mode === 'detail' ? 6 : 4);
    var yt = tickVals(0, maxCount * 1.18, mode === 'detail' ? 5 : 4);

    baseAxes(g, box, spec, mode, x, y, xt, yt);

    for (var i = 0; i < bins; i++) {
      if (!counts[i]) continue;
      var x0 = x(mn + i * step);
      var x1 = x(mn + (i + 1) * step);
      var yTop = y(counts[i]);
      var rect = el('rect', {
        x: (x0 + 0.8).toFixed(1),
        y: yTop.toFixed(1),
        width: Math.max(0, x1 - x0 - 1.6).toFixed(1),
        height: (box.y1 - yTop).toFixed(1),
        class: 'g2'
      }, g);
      var tip = el('title', {}, rect);
      tip.textContent = t('chart.histTip', {
        lo: fmtAuto(mn + i * step),
        hi: fmtAuto(mn + (i + 1) * step),
        n: counts[i]
      });
    }
  }

  function quantile(sorted, p) {
    var pos = (sorted.length - 1) * p;
    var base = Math.floor(pos);
    var rest = pos - base;
    if (sorted[base + 1] === undefined) return sorted[base];
    return sorted[base] + rest * (sorted[base + 1] - sorted[base]);
  }

  function boxStats(values) {
    var s = values.slice().sort(function (a, b) { return a - b; });
    var q1 = quantile(s, 0.25);
    var q3 = quantile(s, 0.75);
    var med = quantile(s, 0.5);
    var iqr = q3 - q1;
    var lo = q1 - 1.5 * iqr;
    var hi = q3 + 1.5 * iqr;
    var inside = s.filter(function (v) { return v >= lo && v <= hi; });
    var outliers = s.filter(function (v) { return v < lo || v > hi; });
    return {
      q1: q1, q3: q3, med: med,
      whiskerLo: inside.length ? inside[0] : s[0],
      whiskerHi: inside.length ? inside[inside.length - 1] : s[s.length - 1],
      outliers: outliers
    };
  }

  function renderBox(g, box, spec, mode) {
    var groups = spec.groups;
    var all = [];
    var stats = groups.map(function (gr) {
      var st = boxStats(gr.values);
      all = all.concat([st.whiskerLo, st.whiskerHi]).concat(st.outliers);
      return { label: gr.label, st: st };
    });

    var ys = extent(all, 0.08);
    var y = scale(ys[0], ys[1], box.y1, box.y0);
    var yt = tickVals(ys[0], ys[1], mode === 'detail' ? 6 : 4);
    var band = (box.x1 - box.x0) / groups.length;
    var bw = Math.min(band * 0.44, mode === 'detail' ? 42 : 28);

    drawYGrid(g, box, y, yt);
    el('line', { x1: box.x0, x2: box.x1, y1: box.y1, y2: box.y1, class: 'axis' }, g);
    drawYLabels(g, box, y, yt);
    axisTitles(g, box, spec, mode);

    stats.forEach(function (item, i) {
      var cx = box.x0 + band * (i + 0.5);
      var st = item.st;
      var yQ1 = y(st.q1), yQ3 = y(st.q3);
      var yMed = y(st.med);
      var yLo = y(st.whiskerLo), yHi = y(st.whiskerHi);

      el('line', { x1: cx, x2: cx, y1: yLo, y2: yQ1, class: 'whisker' }, g);
      el('line', { x1: cx, x2: cx, y1: yQ3, y2: yHi, class: 'whisker' }, g);
      el('line', { x1: cx - bw * 0.32, x2: cx + bw * 0.32, y1: yLo, y2: yLo, class: 'whisker' }, g);
      el('line', { x1: cx - bw * 0.32, x2: cx + bw * 0.32, y1: yHi, y2: yHi, class: 'whisker' }, g);

      var rect = el('rect', {
        x: (cx - bw / 2).toFixed(1),
        y: yQ3.toFixed(1),
        width: bw.toFixed(1),
        height: Math.max(1, yQ1 - yQ3).toFixed(1),
        rx: 1.5,
        class: 'box-fill'
      }, g);
      var tip = el('title', {}, rect);
      tip.textContent = t('chart.boxTip', { label: item.label, med: fmtAuto(st.med) });

      el('line', { x1: cx - bw / 2, x2: cx + bw / 2, y1: yMed, y2: yMed, class: 'median' }, g);

      st.outliers.forEach(function (v) {
        el('circle', {
          cx: cx, cy: y(v), r: mode === 'detail' ? 2.8 : 2.2, class: 'outlier'
        }, g);
      });

      label(g, cx, box.y1 + 16, item.label, 'tick', 'middle');
    });
  }

  function stddev(values) {
    var n = values.length;
    if (n < 2) return 0;
    var mean = values.reduce(function (a, b) { return a + b; }, 0) / n;
    var v = values.reduce(function (a, b) { return a + (b - mean) * (b - mean); }, 0);
    return Math.sqrt(v / (n - 1));
  }

  function renderViolin(g, box, spec, mode) {
    var groups = spec.groups;
    var all = groups.reduce(function (acc, gr) { return acc.concat(gr.values); }, []);
    var ys = extent(all, 0.1);
    var y = scale(ys[0], ys[1], box.y1, box.y0);
    var yt = tickVals(ys[0], ys[1], mode === 'detail' ? 6 : 4);
    var band = (box.x1 - box.x0) / groups.length;
    var half = mode === 'detail' ? 44 : 30;
    var steps = mode === 'detail' ? 52 : 40;

    drawYGrid(g, box, y, yt);
    el('line', { x1: box.x0, x2: box.x1, y1: box.y1, y2: box.y1, class: 'axis' }, g);
    drawYLabels(g, box, y, yt);
    axisTitles(g, box, spec, mode);

    var grid = [];
    for (var i = 0; i <= steps; i++) grid.push(ys[0] + (i / steps) * (ys[1] - ys[0]));

    groups.forEach(function (gr, gi) {
      var cx = box.x0 + band * (gi + 0.5);
      var vals = gr.values;
      var bwv = Math.max(1.06 * stddev(vals) * Math.pow(vals.length, -0.2), (ys[1] - ys[0]) / 90);

      var dens = grid.map(function (yv) {
        var s = 0;
        for (var k = 0; k < vals.length; k++) {
          var z = (yv - vals[k]) / bwv;
          s += Math.exp(-0.5 * z * z);
        }
        return s;
      });
      var maxD = Math.max.apply(null, dens) || 1;

      var right = [], left = [];
      grid.forEach(function (yv, idx) {
        var w = (dens[idx] / maxD) * half;
        var py = y(yv);
        right.push([cx + w, py]);
        left.push([cx - w, py]);
      });

      var path =
        'M' + right[0][0].toFixed(1) + ' ' + right[0][1].toFixed(1) +
        right.slice(1).map(function (p) { return 'L' + p[0].toFixed(1) + ' ' + p[1].toFixed(1); }).join('') +
        left.slice().reverse().map(function (p) { return 'L' + p[0].toFixed(1) + ' ' + p[1].toFixed(1); }).join('') +
        'Z';

      var vp = el('path', { d: path, class: 'violin ' + (gr.cls || 'g1') }, g);
      var tip = el('title', {}, vp);
      tip.textContent = t('chart.nLabel', { label: gr.label, n: vals.length });

      var sorted = vals.slice().sort(function (a, b) { return a - b; });
      var med = quantile(sorted, 0.5);
      el('line', {
        x1: cx - half * 0.34, x2: cx + half * 0.34,
        y1: y(med), y2: y(med), class: 'violin-line'
      }, g);

      label(g, cx, box.y1 + 16, gr.label, 'tick', 'middle');
    });
  }

  function pearson(a, b) {
    var n = a.length;
    var ma = 0, mb = 0;
    for (var i = 0; i < n; i++) { ma += a[i]; mb += b[i]; }
    ma /= n; mb /= n;
    var num = 0, da = 0, db = 0;
    for (var j = 0; j < n; j++) {
      var xa = a[j] - ma, xb = b[j] - mb;
      num += xa * xb; da += xa * xa; db += xb * xb;
    }
    return num / Math.sqrt((da || 1) * (db || 1));
  }

  function renderHeatmap(g, box, spec, mode) {
    var fields = spec.fields;
    var n = fields.length;
    var series = fields.map(function (f) {
      return spec.rows.map(function (d) { return d[f]; });
    });
    var corr = [];
    for (var r = 0; r < n; r++) {
      corr[r] = [];
      for (var c = 0; c < n; c++) corr[r][c] = pearson(series[r], series[c]);
    }

    var cw = (box.x1 - box.x0) / n;
    var ch = (box.y1 - box.y0) / n;

    for (var row = 0; row < n; row++) {
      for (var col = 0; col < n; col++) {
        var v = corr[row][col];
        var mag = Math.abs(v);
        var tier = mag > 0.66 ? 3 : mag > 0.33 ? 2 : 1;
        var cls = 'hm ' + (v >= 0 ? 'hm-pos-' : 'hm-neg-') + tier;
        var rect = el('rect', {
          x: (box.x0 + col * cw + 1).toFixed(1),
          y: (box.y0 + row * ch + 1).toFixed(1),
          width: (cw - 2).toFixed(1),
          height: (ch - 2).toFixed(1),
          rx: 1.5,
          class: cls
        }, g);
        var tip = el('title', {}, rect);
        tip.textContent = fields[row] + ' × ' + fields[col] + ' = ' + v.toFixed(2);

        label(g, box.x0 + col * cw + cw / 2, box.y0 + row * ch + ch / 2 + 3.5,
          v.toFixed(2), 'hm-txt' + (tier === 3 ? ' hi' : ''), 'middle');
      }
      label(g, box.x0 - 9, box.y0 + row * ch + ch / 2 + 3.5, fields[row], 'tick', 'end');
    }

    fields.forEach(function (f, i) {
      label(g, box.x0 + i * cw + cw / 2, box.y1 + 17, f, 'tick', 'middle');
    });

    if (mode === 'detail') {
      label(g, box.x0, box.y1 + 40, t('chart.pearson'), 'axis-title', 'start');
    }
  }

  function renderFacet(g, box, spec, mode) {
    var groups = spec.groups;
    var allPts = groups.reduce(function (acc, gr) { return acc.concat(gr.points); }, []);
    var xs = extent(allPts.map(function (p) { return p[0]; }), 0.06);
    var ys = extent(allPts.map(function (p) { return p[1]; }), 0.09);
    var y = scale(ys[0], ys[1], box.y1, box.y0);
    var gap = mode === 'detail' ? 20 : 9;
    var panelW = (box.x1 - box.x0 - gap * (groups.length - 1)) / groups.length;
    var yt = tickVals(ys[0], ys[1], mode === 'detail' ? 5 : 4);

    drawYLabels(g, box, y, yt);
    axisTitles(g, box, spec, mode);

    groups.forEach(function (gr, i) {
      var px0 = box.x0 + i * (panelW + gap);
      var px1 = px0 + panelW;
      var x = scale(xs[0], xs[1], px0, px1);

      el('rect', {
        x: px0, y: box.y0, width: panelW, height: box.y1 - box.y0, class: 'panel'
      }, g);

      yt.forEach(function (v) {
        el('line', { x1: px0, x2: px1, y1: y(v), y2: y(v), class: 'grid' }, g);
      });

      var xt = tickVals(xs[0], xs[1], 2);
      xt.forEach(function (v) {
        label(g, x(v), box.y1 + 15, fmtAuto(v), 'tick', 'middle');
      });

      label(g, px0 + panelW / 2, box.y0 - 8, gr.label, 'facet-title', 'middle');

      gr.points.forEach(function (p) {
        el('circle', {
          cx: x(p[0]).toFixed(1), cy: y(p[1]).toFixed(1),
          r: mode === 'detail' ? 2.7 : 2.1,
          class: 'mark ' + gr.cls
        }, g);
      });
    });
  }

  /* ---------- entry ---------- */

  function render(container, example, mode) {
    var spec = example.spec;
    var dim = mode === 'detail' ? DETAIL : CARD;
    container.innerHTML = '';

    var svg = el('svg', {
      viewBox: '0 0 ' + dim.w + ' ' + dim.h,
      class: 'chart-svg' + (mode === 'detail' ? ' is-detail' : ''),
      role: 'img',
      'aria-label': example.alt || example.title,
      preserveAspectRatio: 'xMidYMid meet'
    });
    container.appendChild(svg);

    var g = el('g', {}, svg);
    var box = frame(dim.w, dim.h, mode);

    switch (spec.type) {
      case 'scatter': renderScatter(g, box, spec, mode); break;
      case 'line': renderLine(g, box, spec, mode); break;
      case 'area': renderArea(g, box, spec, mode); break;
      case 'bar': renderBar(g, box, spec, mode); break;
      case 'hist': renderHist(g, box, spec, mode); break;
      case 'box': renderBox(g, box, spec, mode); break;
      case 'violin': renderViolin(g, box, spec, mode); break;
      case 'heatmap':
        renderHeatmap(g, {
          x0: mode === 'detail' ? 64 : 52,
          x1: dim.w - (mode === 'detail' ? 22 : 14),
          y0: mode === 'detail' ? 26 : 16,
          y1: dim.h - (mode === 'detail' ? 56 : 38)
        }, spec, mode);
        break;
      case 'facet': renderFacet(g, box, spec, mode); break;
      case 'smooth': renderSmooth(g, box, spec, mode); break;
      default: break;
    }
  }

  window.GG4PY_CHARTS = { render: render };
})();
