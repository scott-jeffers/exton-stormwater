/* Flood Atlas home page: live river columns, Ida replay and watch-card hydrographs.
   Live data: NOAA National Water Prediction Service (api.water.noaa.gov/nwps).
   Ida replay: USGS gage height, Sept. 1-3, 2021, hourly (home/ida2021.json).
   Flood categories are kept here so the page still draws if NWPS is slow; NWPS values replace them when they load. */
(function () {
  'use strict';
  var NWPS = 'https://api.water.noaa.gov/nwps/v1/gauges/';
  var GAUGES = {
    CDFP1: {cats: {action: 8, minor: 9, moderate: 11, major: 13}},
    DWNP1: {cats: {action: 6, minor: 7, moderate: 9, major: 11}},
    PTNP1: {cats: {action: 11, minor: 12.5, moderate: 18, major: 22}}
  };
  var ORDER = ['CDFP1', 'DWNP1', 'PTNP1'];
  var CATS = ['action', 'minor', 'moderate', 'major'];
  var NAME = {normal: 'Normal', action: 'Action stage', minor: 'Minor flooding', moderate: 'Moderate flooding', major: 'Major flooding'};
  var STRIP = {action: '#f5c400', minor: '#f08a24', moderate: '#e0352b', major: '#a23cc8'};
  var reduce = window.matchMedia ? matchMedia('(prefers-reduced-motion: reduce)') : {matches: false};
  var $ = function (s, el) { return (el || document).querySelector(s); };
  var $$ = function (s, el) { return Array.prototype.slice.call((el || document).querySelectorAll(s)); };

  // stage (ft) -> share of the column, with each NWS level at a fixed height so the lines line up across gauges
  function pctOf(stage, c) {
    if (stage == null || isNaN(stage)) return 0;
    var pts = [[0, 0], [c.action, 52], [c.minor, 63], [c.moderate, 74], [c.major, 85], [c.major * 1.7, 100]];
    for (var i = 1; i < pts.length; i++) {
      if (stage <= pts[i][0]) { var a = pts[i - 1], b = pts[i]; return a[1] + (b[1] - a[1]) * (stage - a[0]) / (b[0] - a[0]); }
    }
    return 100;
  }
  function catOf(stage, c) { var k = 'normal'; CATS.forEach(function (n) { if (stage >= c[n]) k = n; }); return k; }
  function fmtTime(d) {
    var h = d.getHours(), m = d.getMinutes();
    return ((h % 12) || 12) + (m ? ':' + (m < 10 ? '0' : '') + m : '') + (h < 12 ? ' AM' : ' PM');
  }
  function fmtDay(d) { return ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'][d.getDay()]; }
  function getJSON(u) { return fetch(u).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }); }

  // ---------- hero columns
  var hero = $('#rivers');
  var live = {};                       // lid -> {stage, time}
  var mode = 'live', t = 0, ida = null, raf = null;

  function paintColumn(lid, stage) {
    var col = $('.col[data-lid="' + lid + '"]', hero); if (!col) return;
    var c = GAUGES[lid].cats, p = Math.min(98, pctOf(stage, c)), cat = stage == null ? null : catOf(stage, c);
    col.style.setProperty('--h', p.toFixed(1) + '%');
    col.classList.toggle('deep', p > 80);
    $('.ft', col).firstChild.nodeValue = stage == null ? '–' : stage.toFixed(1);
    var pill = $('.fa-pill', col);
    if (cat) { pill.dataset.s = cat; pill.textContent = NAME[cat]; } else { pill.textContent = ''; }
    return cat;
  }
  function paintAll(stages) {
    var worst = -1;
    ORDER.forEach(function (lid) {
      var cat = paintColumn(lid, stages[lid]);
      var r = CATS.indexOf(cat); if (r > worst) worst = r;
    });
    var strip = $('#stageStrip');
    strip.style.background = worst >= 0 ? STRIP[CATS[worst]] : '';
    strip.classList.toggle('on', worst >= 0);
    hero.closest('.hero').classList.toggle('alarm', worst >= 2);
  }
  function liveStages() { var s = {}; ORDER.forEach(function (l) { s[l] = live[l] ? live[l].stage : null; }); return s; }

  // ---------- Ida replay
  var btn = $('#idaPlay'), slider = $('#idaT'), clock = $('#idaClock'), label = $('#idaLabel');
  function idaStages(tt) {
    var s = {}, n = ida.g.CDFP1.stage.length - 1, x = tt / 100 * n, i = Math.floor(x), f = x - i;
    ORDER.forEach(function (l) { var a = ida.g[l].stage; s[l] = i >= n ? a[n] : a[i] + (a[i + 1] - a[i]) * f; });
    return s;
  }
  function idaClock(tt) {
    var n = ida.g.CDFP1.stage.length - 1, d = new Date(Date.parse(ida.start) + Math.round(tt / 100 * n) * 3600e3);
    // show Eastern time whatever the visitor's zone
    var et = new Date(d.toLocaleString('en-US', {timeZone: 'America/New_York'}));
    return ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'][et.getDay()] + ', Sept. ' + et.getDate() + ', ' + fmtTime(new Date(2000, 0, 1, et.getHours()));
  }
  function setT(tt) {
    t = tt; slider.value = tt;
    if (!ida) return;
    mode = 'ida';
    paintAll(idaStages(tt));
    clock.textContent = idaClock(tt);
    slider.setAttribute('aria-valuetext', clock.textContent);
    label.textContent = 'Ida, 2021';
    $('#back').hidden = false;
  }
  function backToLive() {
    stop(); mode = 'live'; t = 0; slider.value = 0;
    label.textContent = 'Replay Ida, 2021'; $('#back').hidden = true;
    clock.textContent = liveClock();
    paintAll(liveStages());
  }
  function stop() { if (raf) cancelAnimationFrame(raf); raf = null; setBtn(false); }
  function setBtn(playing) {
    btn.setAttribute('aria-pressed', playing ? 'true' : 'false');
    $('.lbl', btn).textContent = playing ? 'Pause' : (t > 0 && t < 100 ? 'Resume' : 'Replay Ida');
  }
  function play() {
    if (raf) { stop(); return; }
    loadIda().then(function () {
      if (reduce.matches) { setT(38); setBtn(false); return; }   // jump to Ida's crest at Chadds Ford
      var from = t >= 100 ? 0 : t, start = performance.now(), dur = 12000 * (100 - from) / 100;
      setBtn(true);
      (function step(now) {
        var x = Math.min(100, from + (now - start) / dur * (100 - from));
        setT(x);
        if (x < 100) raf = requestAnimationFrame(step); else { raf = null; setBtn(false); if (autoRun) settleBack(); }
      })(start);
    });
  }
  var idaP = null;
  function loadIda() { return idaP || (idaP = getJSON('home/ida2021.json').then(function (j) { ida = j; })); }
  // first visit: play Ida once, then settle back to live levels.
  // Skipped when any gauge is at action stage or higher (live comes first), for reduced motion, and after the first time this session.
  var autoRun = false, touched = false;
  function touch() { touched = true; autoRun = false; }
  function settleBack() { autoRun = false; setTimeout(function () { if (!touched && mode === 'ida' && !raf) backToLive(); }, 1500); }
  function maybeAuto() {
    if (reduce.matches || touched || mode !== 'live') return;
    var seen = false, flooding = false;
    ORDER.forEach(function (l) { if (live[l]) { seen = true; if (live[l].stage >= GAUGES[l].cats.action) flooding = true; } });
    if (!seen || flooding) return;
    try { if (sessionStorage.getItem('faIdaAuto')) return; sessionStorage.setItem('faIdaAuto', '1'); } catch (e) {}
    setTimeout(function () { if (touched || mode !== 'live') return; autoRun = true; play(); }, 1200);
  }

  btn.addEventListener('click', function () { touch(); play(); });
  slider.addEventListener('input', function () { touch(); if (raf) stop(); loadIda().then(function () { setT(+slider.value); setBtn(false); }); });
  $('#back').addEventListener('click', function () { touch(); backToLive(); });

  // ---------- live data
  var lastTime = null;
  function liveClock() { return lastTime ? 'Now, ' + fmtTime(lastTime) : 'Loading gauges…'; }

  function card(lid, sf) {
    var el = $('.watch[data-lid="' + lid + '"]'); if (!el) return;
    var c = GAUGES[lid].cats, svg = $('svg', el), W = 360, H = 200;
    var y = function (s) { return H - pctOf(s, c) * 1.6; };
    var ob = ((sf.observed || {}).data || []).filter(function (d) { return d.primary > -900; });
    var fc = ((sf.forecast || {}).data || []).filter(function (d) { return d.primary > -900; });
    if (!ob.length) return;
    var now = Date.parse(ob[ob.length - 1].validTime), x = function (d) { return (Date.parse(d.validTime) - now) / 864e5 * (W / 2) + W / 2; };
    ob = ob.filter(function (d) { return x(d) >= 0; });
    fc = fc.filter(function (d) { var xx = x(d); return xx > W / 2 && xx <= W; });
    var line = function (arr) { return arr.map(function (d, i) { return (i ? 'L' : 'M') + x(d).toFixed(1) + ' ' + y(d.primary).toFixed(1); }).join(''); };
    var o = line(ob);
    $('.obs', svg).setAttribute('d', o);
    $('.obs-fill', svg).setAttribute('d', o + 'L' + W / 2 + ' ' + H + 'L' + x(ob[0]).toFixed(1) + ' ' + H + 'Z');
    var last = ob[ob.length - 1];
    $('.fct', svg).setAttribute('d', fc.length ? line([last].concat(fc)) : '');
    $('.l-action', svg).setAttribute('y1', y(c.action)); $('.l-action', svg).setAttribute('y2', y(c.action));
    $('.l-minor', svg).setAttribute('y1', y(c.minor)); $('.l-minor', svg).setAttribute('y2', y(c.minor));
    $('.ft', el).firstChild.nodeValue = last.primary.toFixed(1);
    var cat = catOf(last.primary, c), pill = $('.fa-pill', el); pill.dataset.s = cat; pill.textContent = NAME[cat];
    var pk = fc.reduce(function (m, d) { return !m || d.primary > m.primary ? d : m; }, null);
    if (pk && pk.primary > last.primary + 0.05) {
      var d = new Date(pk.validTime);
      $('.crest', el).textContent = 'Crest forecast ' + pk.primary.toFixed(1) + ' ft, ' + fmtDay(d) + ' ' + fmtTime(new Date(2000, 0, 1, d.getHours()));
    } else $('.crest', el).textContent = fc.length ? 'Forecast: steady or falling' : 'No NWS forecast at this gauge';
  }

  var settled = 0;
  ORDER.forEach(function (lid) {
    getJSON(NWPS + lid).then(function (g) {
      var fc = ((g.flood || {}).categories) || {};
      CATS.forEach(function (k) { if (fc[k] && fc[k].stage > 0) GAUGES[lid].cats[k] = fc[k].stage; });
    }).catch(function () {}).then(function () {
      return getJSON(NWPS + lid + '/stageflow');
    }).then(function (sf) {
      var ob = ((sf.observed || {}).data || []).filter(function (d) { return d.primary > -900; });
      var last = ob[ob.length - 1];
      if (last) {
        live[lid] = {stage: last.primary};
        var tm = new Date(last.validTime); if (!lastTime || tm > lastTime) lastTime = tm;
      }
      card(lid, sf);
      if (mode === 'live') { paintAll(liveStages()); clock.textContent = liveClock(); }
    }).catch(function () {
      if (mode === 'live' && !lastTime) clock.textContent = 'Live gauges unavailable';
      var el = $('.watch[data-lid="' + lid + '"] .crest'); if (el) el.textContent = 'Live gauge unavailable';
    }).then(function () { if (++settled === ORDER.length) maybeAuto(); });
  });

  // fill from empty on load: start the columns at zero, then let the live values rise in
  paintAll({});
})();
