/* Flood Atlas shared top bar.
   Include right after <body>, with the page's id:
     <script src="../shared/shell.js" data-page="brandywine" data-strip></script>
   Options (data- attributes on the script tag):
     data-page   id from PAGES below ("home" on the home page)
     data-strip  draw the 4px stage strip under the bar (flood watches); set it with FloodAtlas.stage('minor')
     data-slim   34px bar for the community guides, with a link to the nearest live watch
     data-no-terms  don't ask for agreement here (the license page)
     data-live   id of the watch to link from a slim bar
   Elements anywhere on the page with data-fa-status="<watch id>" get a live NWS stage pill.
   To add a page to the site, add it to PAGES. */
(function () {
  'use strict';
  var me = document.currentScript;
  var ROOT = new URL('..', me.src).href;                 // flood-atlas.com root, also from the subdomain
  var opt = me.dataset;
  var PAGES = [
    {g: 'watch', id: 'brandywine', name: 'Brandywine Flood Watch', short: 'Brandywine', sub: 'Five NWS gauges, Chester County', href: 'Brandywine/', lids: ['DWNP1', 'CDFP1', 'MODP1', 'COTP1', 'HNBP1']},
    {g: 'watch', id: 'valley-creek', name: 'Valley Creek Flood Watch', short: 'Valley Creek', sub: 'Exton and West Whiteland', href: 'ValleyCreek/', lids: ['DWNP1']},
    {g: 'watch', id: 'upper-providence', name: 'Upper Providence Flood Watch', short: 'Upper Providence', sub: 'Schuylkill and Perkiomen, Montgomery County', href: 'https://upper-providence.flood-atlas.com/Dashboard/', lids: ['PTNP1', 'GRAP1']},
    {g: 'atlas', id: 'atlas', name: 'Brandywine Flood Atlas', sub: 'Ida, five years on: models, claims and projects', href: 'Atlas/'},
    {g: 'atlas', id: 'ridley-creek', name: 'Ridley Creek flood model', sub: 'Draft depths, 10-year and 100-year storms', href: 'RidleyCreek/'},
    {g: 'guide', id: 'west-whiteland', name: 'West Whiteland', sub: 'Township flooding and stormwater guide', href: 'WestWhiteland/'},
    {g: 'guide', id: 'morrisville', name: 'Rain Ready Morrisville', sub: 'Borough guide, Bucks County', href: 'Morrisville/'}
  ];
  var GROUPS = [['watch', 'Flood watches', '#watches'], ['atlas', 'Atlas', 'Atlas/'], ['guide', 'Community guides', '#guides']];
  var CATNAME = {normal: 'Normal', action: 'Action stage', minor: 'Minor flooding', moderate: 'Moderate flooding', major: 'Major flooding'};
  var RANK = {normal: 0, action: 1, minor: 2, moderate: 3, major: 4};

  function url(h) { return /^https?:/.test(h) ? h : ROOT + h; }
  function esc(s) { return String(s).replace(/[&<>"']/g, function (c) { return {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]; }); }
  function page(id) { for (var i = 0; i < PAGES.length; i++) if (PAGES[i].id === id) return PAGES[i]; return null; }
  var cur = page(opt.page);
  var MARK = '<svg viewBox="0 0 32 32" aria-hidden="true"><rect x="14" y="2" width="4" height="20" rx="1" fill="#fff"/><g fill="#fff"><rect x="18" y="5" width="5" height="1.8"/><rect x="18" y="10" width="3.5" height="1.8"/><rect x="18" y="15" width="5" height="1.8"/></g><path d="M3 23c3-2.4 5-2.4 8 0s5 2.4 8 0 5-2.4 8 0M3 29c3-2.4 5-2.4 8 0s5 2.4 8 0 5-2.4 8 0" fill="none" stroke="#8fc6e0" stroke-width="2.4" stroke-linecap="round"/></svg>';
  var CARET = '<svg viewBox="0 0 10 10" aria-hidden="true"><path d="M1.5 3.5 5 7l3.5-3.5" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>';

  // ---------- bar
  var bar = document.createElement('div');
  bar.className = 'fa-bar' + (opt.slim != null ? ' fa-slim' : '');
  bar.setAttribute('role', 'banner');
  var h = '<a class="fa-home" href="' + ROOT + '" aria-label="Flood Atlas home">' + MARK + '<span>Flood Atlas</span></a>';
  if (opt.slim != null) {
    var lw = page(opt.live);
    if (lw) h += '<a class="fa-live" href="' + url(lw.href) + '">Live: <b>' + esc(lw.name) + '</b></a>';
  } else {
    if (cur) h += '<span class="fa-crumb">/<button type="button" class="fa-sw" aria-expanded="false" aria-controls="faMenu"><span>' + esc(cur.name) + '</span>' + CARET + '</button></span>';
    // section links only on the home page; elsewhere the page menu does that job
    if (!cur) h += '<nav class="fa-nav" aria-label="Flood Atlas">' + GROUPS.map(function (g) {
      var on = cur && cur.g === g[0];
      return '<a href="' + url(g[2]) + '"' + (on ? ' aria-current="true"' : '') + '>' + g[1] + '</a>';
    }).join('') + '<a href="' + ROOT + '#join">Your area</a></nav>';
    h += '<div class="fa-menu" id="faMenu" hidden>' + GROUPS.map(function (g) {
      return '<div class="fa-grp"><h2>' + g[1] + '</h2>' + PAGES.filter(function (p) { return p.g === g[0]; }).map(function (p) {
        return '<a href="' + url(p.href) + '"' + (cur === p ? ' aria-current="page"' : '') + '><span>' + esc(p.name) + '<small>' + esc(p.sub) + '</small></span>' +
          (p.lids ? '<span class="fa-pill" data-fa-status="' + p.id + '" data-short></span>' : '') + '</a>';
      }).join('') + '</div>';
    }).join('') + '</div>';
  }
  bar.innerHTML = h;
  var strip = null;
  if (opt.strip != null) { strip = document.createElement('div'); strip.className = 'fa-strip'; strip.setAttribute('aria-hidden', 'true'); }
  // the bar goes where the script tag is (right after <body>, or after a skip link)
  var body = document.body;
  me.parentNode.insertBefore(bar, me);
  if (strip) me.parentNode.insertBefore(strip, me);
  // the notice a first-time visitor agrees to: one answer covers every page here and on the subdomain
  if (opt.noTerms == null) { var terms = document.createElement('script'); terms.src = ROOT + 'shared/terms.js'; document.head.appendChild(terms); }
  // full-height map apps (#app) shrink by the bar's height; #app is parsed after this script runs
  function markApp() { if (document.getElementById('app')) body.classList.add('fa-app'); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', markApp); else markApp();

  var sw = bar.querySelector('.fa-sw'), menu = bar.querySelector('.fa-menu');
  function setMenu(open) {
    if (!sw) return;
    sw.setAttribute('aria-expanded', open ? 'true' : 'false'); menu.hidden = !open;
    if (open) fillPills(menu);
  }
  if (sw) {
    sw.addEventListener('click', function (e) { e.stopPropagation(); setMenu(menu.hidden); });
    document.addEventListener('click', function (e) { if (!menu.hidden && !menu.contains(e.target)) setMenu(false); });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && !menu.hidden) { setMenu(false); sw.focus(); } });
  }

  // ---------- live NWS stage per watch (NOAA National Water Prediction Service)
  var NWPS = 'https://api.water.noaa.gov/nwps/v1/gauges/';
  var cache = {};
  function gauge(lid) {
    if (cache[lid]) return cache[lid];
    var key = 'fa-g-' + lid;
    try { var c = JSON.parse(sessionStorage.getItem(key)); if (c && Date.now() - c.t < 6e5) return (cache[lid] = Promise.resolve(c.v)); } catch (e) {}
    return (cache[lid] = fetch(NWPS + lid).then(function (r) { if (!r.ok) throw 0; return r.json(); }).then(function (j) {
      var fc = (((j.status || {}).observed || {}).floodCategory || '').toLowerCase();
      var cat = fc === 'no_flooding' ? 'normal' : (RANK[fc] != null ? fc : null);
      var m = /\b(?:at|below|near|above)\s+(.+)$/i.exec(j.name || '');
      var v = {cat: cat, where: m ? m[1].replace(/,.*$/, '') : (j.name || lid)};
      try { sessionStorage.setItem(key, JSON.stringify({t: Date.now(), v: v})); } catch (e) {}
      return v;
    }).catch(function () { return {cat: null}; }));
  }
  function watchStatus(id) {
    var p = page(id); if (!p || !p.lids) return Promise.resolve(null);
    return Promise.all(p.lids.map(gauge)).then(function (gs) {
      var ok = gs.filter(function (g) { return g.cat; });
      if (!ok.length) return null;
      var worst = ok.reduce(function (a, b) { return RANK[b.cat] > RANK[a.cat] ? b : a; });
      return worst;
    });
  }
  function fillPills(scope, skipMenu) {
    var els = (scope || document).querySelectorAll('[data-fa-status]');
    Array.prototype.forEach.call(els, function (el) {
      if (el.dataset.done || (skipMenu && el.closest('.fa-menu'))) return; el.dataset.done = '1';
      watchStatus(el.dataset.faStatus).then(function (s) {
        if (!s) return;
        el.dataset.s = s.cat;
        el.textContent = s.cat === 'normal' ? 'Normal' : (el.dataset.short != null ? CATNAME[s.cat].replace(/ stage| flooding/, '') : CATNAME[s.cat]) + ' at ' + s.where;
      });
    });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', function () { fillPills(document.body, true); });
  else fillPills(document.body, true);

  window.FloodAtlas = {
    pages: PAGES,
    watchStatus: watchStatus,
    // the watch's own status, from its Conditions card: normal | action | minor | moderate | major
    stage: function (s) { if (strip) { strip.dataset.s = s; strip.title = CATNAME[s] || ''; } }
  };
})();
