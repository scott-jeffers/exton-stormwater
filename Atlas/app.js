'use strict';
// =================================================================== shared
const $ = id => document.getElementById(id);
const fmt = n => n == null ? '–' : Math.round(n).toLocaleString();
const pct = (a, b) => { if (a == null || !b) return '–'; const d = (a - b) / b * 100; const c = Math.abs(d) <= 15 ? 'pos' : Math.abs(d) <= 35 ? 'mid' : 'neg'; return `<span class="${c}">${d > 0 ? '+' : ''}${d.toFixed(0)}%</span>`; };
const st = (c, t) => `<span class="st ${c}">${t}</span>`;
const esc = t => String(t ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;');
const get = u => fetch(u + (u.includes('?') ? '&' : '?') + 'v=' + Date.now()).then(r => r.json());
// on laptops the page shrinks to --k (shared/scale.js): text in charts is set larger there, so it stays 12 pixels on the glass
const K = () => parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--k')) || 1;
const textPx = n => K() < 1 ? Math.max(n, 12) : n;  // Chart.js charts are scaled back to 100% in style.css
const plotW = () => K() < 1 ? Math.floor(440 * K()) : 520;  // the story's small charts: a narrower drawing, so its labels come out larger
const isPhone = () => window.innerWidth <= 900;
const popW = () => isPhone() ? Math.min(270, window.innerWidth - 70) : 330;
L.Map.mergeOptions({zoomControl: !isPhone(), tap: true});
L.Popup.mergeOptions({maxHeight: isPhone() ? Math.round(window.innerHeight * 0.32) : null, autoPanPaddingTopLeft: L.point(12, 12), autoPanPaddingBottomRight: L.point(12, 12)});
const base = () => [
  L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}', {attribution: 'Esri, HERE, Garmin, OpenStreetMap', maxNativeZoom: 16, maxZoom: 19}),
  L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Reference/MapServer/tile/{z}/{y}/{x}', {maxNativeZoom: 16, maxZoom: 19, pane: 'shadowPane'})];
// FEMA flood zones (NFHL) via the ArcGIS REST export endpoint, as 256 px tiles (the NFHL WMS endpoint is unreliable)
const FEMA_DL = encodeURIComponent(JSON.stringify([{id: 28, source: {type: 'mapLayer', mapLayerId: 28}, drawingInfo: {showLabels: false}}]));
const FemaTiles = L.TileLayer.extend({ getTileUrl(c) { const s = this.getTileSize(), nw = c.scaleBy(s), se = nw.add(s), m = this._map, z = c.z;
  const a = L.CRS.EPSG3857.project(m.unproject(nw, z)), b = L.CRS.EPSG3857.project(m.unproject(se, z));
  return `https://hazards.fema.gov/arcgis/rest/services/public/NFHL/MapServer/export?bbox=${a.x},${b.y},${b.x},${a.y}&bboxSR=3857&imageSR=3857&size=${s.x},${s.y}&dynamicLayers=${FEMA_DL}&transparent=true&format=png32&dpi=${Math.max(4, Math.min(96, Math.floor(96 * 30000 / ((b.x - a.x) / s.x * 96 / 0.0254))))}&f=image`; },
  // FEMA's zone layer only draws at scales larger than 1:36,112; the lower dpi above keeps it drawing at watershed zooms.
  // Its own pane sits above the flood-depth images (overlayPane, 400) and below markers.
  onAdd(map) { if (!map.getPane('femaPane')) { const p = map.createPane('femaPane'); p.style.zIndex = 450; p.style.pointerEvents = 'none'; } L.TileLayer.prototype.onAdd.call(this, map); } });
// below zoom 13 a pre-rendered image of the zones (tools/fema_overlay.py) stands in for the live tiles, which FEMA leaves blank there
const FEMA_WIDE = ['../Brandywine/data/fema_wide.png', [[39.86, -75.99], [40.15, -75.55]]];
const femaLayer = () => { const t = new FemaTiles('', {opacity: .6, attribution: 'FEMA NFHL', minZoom: 13, maxZoom: 19, pane: 'femaPane'});
  const g = L.layerGroup([t]), img = L.imageOverlay(FEMA_WIDE[0], FEMA_WIDE[1], {opacity: .6, pane: 'femaPane'});
  const sync = () => { const m = g._map; if (!m) return; const lo = m.getZoom() < 13; if (lo && !g.hasLayer(img)) g.addLayer(img); else if (!lo && g.hasLayer(img)) g.removeLayer(img); };
  let mm = null;
  g.on('add', () => { mm = g._map; if (!mm.getPane('femaPane')) { const p = mm.createPane('femaPane'); p.style.zIndex = 450; p.style.pointerEvents = 'none'; } sync(); mm.on('zoomend', sync); });
  g.on('remove', () => { if (mm) mm.off('zoomend', sync); if (g.hasLayer(img)) g.removeLayer(img); });
  return g; };
const esri = (s, o) => L.tileLayer(`https://server.arcgisonline.com/ArcGIS/rest/services/${s}/MapServer/tile/{z}/{y}/{x}`, Object.assign({maxZoom: 19}, o));
const basemaps = () => ({
  'Light gray': L.layerGroup(base()),
  'Streets': esri('World_Street_Map', {attribution: 'Esri, HERE, Garmin, OpenStreetMap'}),
  'Satellite': L.layerGroup([esri('World_Imagery', {attribution: 'Esri, Maxar, Earthstar Geographics'}), esri('Reference/World_Boundaries_and_Places', {pane: 'shadowPane'})]),
  'Topographic': esri('World_Topo_Map', {attribution: 'Esri, USGS, NOAA'})});
// USGS marks as photo thumbnails when zoomed in, dots when zoomed out
function hwmSmart(map) {
  const dots = hwmLayer(), thumbs = L.layerGroup(), g = L.layerGroup();
  idaHwm.then(H => H.forEach(h => { const ic = h.ph.length
      ? L.divIcon({className: 'hwmth', iconSize: [38, 38], iconAnchor: [19, 19], html: `<span style="background-image:url(photos/ida/${h.ph[0]}.jpg)"></span>`})
      : L.divIcon({className: 'hwmth none', iconSize: [14, 14], iconAnchor: [7, 7], html: '<span></span>'});
    L.marker([h.lat, h.lon], {icon: ic, title: h.place || h.stream}).bindPopup(() => hwmPopup(h), {maxWidth: popW(), minWidth: 220}).addTo(thumbs); }));
  const sync = () => { if (!map.hasLayer(g)) return; const z = map.getZoom() >= 15; g.clearLayers(); g.addLayer(z ? thumbs : dots); };
  map.on('zoomend', sync); g.on('add', () => setTimeout(sync, 0));
  return g;
}
$('draft').onclick = e => e.currentTarget.classList.toggle('open');

// ---- Brandywine reference data
const IMGV = '20261201b';

// ---- flood depth: the four storms with lidar-detail map tiles (shared with Brandywine Flood Watch) draw from those
// tiles (~1.8 m); other runs use the per-model images (~8 m). Tiles: R,G = depth x100 ft, A = wet.
const TILED = {p03: '10yr-6-hr', p14: '10yr-24-hr', p17: '100yr-24-hr', p19w: 'ida2021'}, TBASE = '../Brandywine/data/tiles/', tHave = {};
const DCOL = [[198, 219, 239], [158, 202, 225], [107, 174, 214], [49, 130, 189], [8, 81, 156], [8, 48, 107]], DBIN = [0.5, 1, 2, 4, 8];
const DepthTiles = L.GridLayer.extend({
  createTile(c, done) {
    const t = document.createElement('canvas'); t.width = t.height = 256; const st = this.options.storm, key = `${c.z}/${c.x}/${c.y}`;
    (tHave[st] = tHave[st] || fetch(TBASE + st + '/tiles.json?v=' + IMGV).then(r => r.json()).then(j => new Set(j.have)).catch(() => new Set()))
      .then(h => { if (!h.has(key)) return null; return fetch(`${TBASE}${st}/${key}.png?v=${IMGV}`).then(r => r.ok ? r.blob() : null); })
      .then(b => b ? createImageBitmap(b, {colorSpaceConversion: 'none', premultiplyAlpha: 'none'}) : null)
      .then(bm => { if (bm) { const x = t.getContext('2d'); x.drawImage(bm, 0, 0); const im = x.getImageData(0, 0, 256, 256), d = im.data;
          for (let i = 0; i < d.length; i += 4) { if (!d[i + 3]) continue; const ft = (d[i] * 256 + d[i + 1]) / 100; let k = 0; while (k < DBIN.length && ft >= DBIN[k]) k++;
            const col = DCOL[k]; d[i] = col[0]; d[i + 1] = col[1]; d[i + 2] = col[2]; d[i + 3] = 215; }
          x.putImageData(im, 0, 0); } done(null, t); }).catch(() => done(null, t));
    return t; }
});
const depthLayers = (plan, rs, opacity) => TILED[plan] ? [new DepthTiles({storm: TILED[plan], opacity, minNativeZoom: 10, maxNativeZoom: 16, maxZoom: 19, interactive: false, className: 'dtiles'})]
  : rs.map(r => L.imageOverlay('results/img/' + r.model + '_' + plan + '.png?v=' + IMGV, r.bounds, {opacity, interactive: false}));
const MODELNAME = {M01: 'Valley Creek (Exton)', M03: 'Upper East Branch', M12: 'Buck & Doe Run', M02: 'Downingtown', M04: 'Coatesville', M05: 'Main stem'};
const MODELORDER = ['M03', 'M01', 'M12', 'M02', 'M04', 'M05'];
const STORMS = [{id: 'p19w', name: 'Ida 2021, best match (radar rain, wet ground)'}, {id: 'p17', name: '100-year, 24-hour storm'}, {id: 'p14', name: '10-year, 24-hour storm'}, {id: 'p03', name: '10-year, 6-hour storm'}, {id: 'p19', name: 'Ida 2021, radar rain, normal ground'}];
const PROJ = [ // 2025 Flood Study priority projects in PA; last field 1 = location approximate
 ['Main stem','East Penn Railroad bridge replacement','Chadds Ford/Pennsbury','High','M05',39.8706,-75.5941,1],
 ['Main stem','US Rte 1 bridge replacement','Chadds Ford/Pennsbury','High','M05',39.8716,-75.5933,1],
 ['Main stem','PA Dam No. 1 removal','Chadds Ford/Pennsbury','Low','M05',39.8724,-75.5926,1],
 ['Main stem','Conservancy floodplain restoration','Chadds Ford/Pennsbury','Medium','M05',39.8734,-75.5917,1],
 ['East Branch','Rte 322 bridge replacement','East Bradford','Low','M02',39.99498,-75.69899,0],
 ['East Branch','Rte 30 Bus./Lancaster Ave bridge replacement','Downingtown','High','M02',40.00589,-75.70518,0],
 ['East Branch','Barneston Dam upgrades (labyrinth weir)','Wallace','High','M03',40.10164,-75.7902,0],
 ['West Branch','Reading Wilm. Northern RR bridge replacement','Modena','Medium','M04',39.9626,-75.8009,1],
 ['West Branch','Cleveland Cliffs rail bridge replacement','South Coatesville','Low','M04',39.9729,-75.8172,1],
 ['West Branch','East Glencrest Rd bridge replacement','Valley','Low','M04',39.98641,-75.82722,0],
 ['Beaver Creek','Lloyd Ave bridge replacement','Caln','Low','M02',40.00319,-75.72457,0],
 ['Beaver Creek','Manor Ave bridge replacement','Downingtown','High','M02',40.00752,-75.71178,0]];
const DAMS = [
 ['Barneston','East Branch (Wallace)','Dry dam','M03','Study: modeled 100-yr outflow 1,297 cfs',40.10164,-75.7902],
 ['Marsh Creek Reservoir','Marsh Creek','Impoundment','M03','Study: Ida outflow ~369 cfs, pool ~365.5 ft (+6 ft)',40.05538,-75.71685],
 ['Wharton Blvd','Marsh Creek tributary','Stormwater dam','M03','Not in the Study',40.05974,-75.68335],
 ['Beaver Creek','Beaver Creek','Dry dam','M02','Study: restricts flow up to the 100-yr (rehab 2021–22)',40.03065,-75.78235],
 ['Hibernia (Chambers Lake)','Birch Run','Impoundment','M04','Study: restricts flow up to the 100-yr (rehab 2020)',40.02854,-75.84878]];
const GAUGES = [ // id, name, lat, lon, Study recommendation, gauge-record Q10, Q100, Ida peak
 ['01480300','West Branch near Honey Brook',40.0728,-75.8611,'Review/revise NWS flood stage',3071,6300,null],
 ['01480500','West Branch at Coatesville',39.9857,-75.8274,'Review/revise NWS flood stage',5115,11746,null],
 ['01480617','West Branch at Modena',39.9618,-75.8013,'Review/revise NWS flood stage',6440,14155,12300],
 ['01480675','Marsh Creek near Glenmoore',40.0978,-75.7416,'',531,1029,null],
 ['01480700','East Branch near Downingtown (Dowlin Forge)',40.0347,-75.7085,'Develop a new NWS flood stage',5505,11591,16100],
 ['01480870','East Branch below Downingtown',39.9687,-75.6733,'Review/revise NWS flood stage',7578,14861,21000],
 ['01481000','Brandywine Creek at Chadds Ford',39.8697,-75.5935,'Review/revise NWS flood stage',15434,31913,49000]];
const HWM = [ // name, lat, lon, Ida mark (USGS, NAVD88), USGS id (quality), model even rain, model radar, model radar + wet soil (AMC III). Source: USGS ScienceBase item 63a32236d34e176674f520be (Sept2021_HWMs.xlsx)
 ['Below Rte 322',39.99414,-75.69721,231.0,'PACHE31546 (Good)',227.2,228.3,231.5],
 ['Rte 322 (Downingtown Pike)',39.99453,-75.69834,231.6,'PACHE31547 (Good)',227.8,228.9,232.0],
 ['Brandywine Ave',39.99560,-75.70055,232.5,'PACHE31548 (Good)',228.9,230.0,233.0],
 ['Kerr Park (Duff Alley)',40.00161,-75.70904,237.0,'PACHE31549 (Excellent)',233.2,233.9,236.1],
 ['Pennsylvania Ave',40.00785,-75.70495,241.5,'PACHE31550 (Fair)',237.5,238.0,239.7],
 ['Below Rte 282',40.01047,-75.70586,241.9,'PACHE31551 (Fair)',238.5,238.9,240.4],
 ['Rte 282 (Wallace Ave)',40.01361,-75.70434,243.8,'PACHE31554 (Fair)',242.9,243.0,243.7],
 ['Above Rte 282 (Norwood Rd)',40.01539,-75.70383,248.2,'PACHE31553 (Good)',246.2,246.3,247.3],
 ['Rte 30 Bypass',40.01770,-75.70508,251.5,'PACHE31552 (Good)',248.9,249.0,250.1],
 ['Above Rte 30 Bypass',40.02030,-75.70555,255.1,'PACHE31555 (Good)',253.4,253.5,255.6],
 ['Dowlin Forge Rd (USGS 01480700)',40.03522,-75.70803,270.8,'PACHE31557 (Fair)',267.4,267.3,270.1],
 ['Above Dowlin Forge',40.04049,-75.70718,273.8,'PACHE31556 (Good)',273.0,272.7,275.4]];
const RAIN = [['Modena',7.02,7.10],['Chester Springs',6.18,6.31],['Glenmoore (Marsh Creek)',4.99,5.04],['EB below Downingtown',5.83,6.20],['Marshallton',5.25,6.18],['Chambers Lake (Hibernia)',5.82,4.60],['Chadds Ford',3.28,2.70]];
const usgsLink = id => `<a href="https://waterdata.usgs.gov/monitoring-location/${id}/" target="_blank" rel="noopener">USGS ${id}</a>`;

let R = null;   // Brandywine results
const results = get('results/results.json').then(j => (R = j));

// =================================================================== router
const inited = {};
const TECH = ['technical', 'status', 'brandywine', 'checks', 'sources'];
const ALIAS = {overview: 'story', program: 'status', dashboards: 'story', place: 'places'};
const TITLES = {story: '', places: 'Places', projects: 'Projects', library: 'Library', technical: 'Technical', status: 'Model status', brandywine: 'Brandywine models', checks: 'Checks against measurements', sources: 'Methods and sources', about: 'About'};
function show(page, sub) {
  page = ALIAS[page] || page;
  if (!$('p-' + page)) page = 'story';
  document.querySelectorAll('section.page').forEach(s => s.classList.toggle('on', s.id === 'p-' + page));
  const navp = TECH.includes(page) ? 'technical' : page;
  document.querySelectorAll('#nav a').forEach(a => { const on = a.dataset.p === navp; a.classList.toggle('on', on); if (on) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current'); });
  document.title = (TITLES[page] ? TITLES[page] + ' · ' : '') + 'Brandywine Flood Atlas';
  if (!inited[page]) { inited[page] = true; ({story: initStory, places: initPlaces, status: initProgram, projects: initProjects, library: initLibrary, technical: initTechnical, brandywine: initBrandywine, checks: initChecks}[page] || (() => {}))(); }
  if (page === 'brandywine' && sub) bTab(sub);
  if (page === 'projects' && window._openProject) { const w = sessionStorage.getItem('openProject'); if (w) { sessionStorage.removeItem('openProject'); setTimeout(() => window._openProject(w), 200); } }
  if (page === 'places' && sub && sub.startsWith('@') && window._checkPoint) { const [a, b] = sub.slice(1).split(',').map(Number); window._checkPoint(a, b, null); }
  else if (page === 'places' && sub && window._openPlace) window._openPlace(decodeURIComponent(sub));
  if (page === 'places' && window._runGeo) window._runGeo();
  setTimeout(() => { ['_mapP', '_mapB', '_mapS', '_mapPr', '_mapPl', '_mapF'].forEach(k => { if (window[k]) window[k].invalidateSize(); }); }, 60);
}
function route() {
  const h = location.hash.slice(1);
  if (h === 'news') { show('technical'); setTimeout(() => $('news').scrollIntoView(), 80); return; }
  if (h === 'dashboards') { show('story'); setTimeout(() => document.querySelector('[data-v=next]').scrollIntoView(), 80); return; }
  if (h === 'flood' || h.startsWith('s-')) { show('story'); setTimeout(() => $(h) && $(h).scrollIntoView({behavior: 'smooth'}), 60); return; }
  const [page, ...rest] = h.split('/'); const sub = rest.join('/');
  show(page || 'story', sub); if (!sub) window.scrollTo(0, 0);
}
window.addEventListener('hashchange', route);

// =================================================================== story / projects / library shared
const PSTAT = {'Complete': '#2f6b4f', 'Underway': '#4b3f8f', 'Funded': '#7a68b8', 'Applied': '#a99ad6', 'Recommended': '#b7862b', 'Further study': '#8b97a3', 'Not recommended': '#c8ced4'};
const money = n => n == null ? '' : n >= 1e6 ? '$' + (n / 1e6).toFixed(n >= 1e7 ? 0 : 1) + 'M' : '$' + Math.round(n / 1000) + 'k';
const projects = get('data/projects.json'), nfip = get('data/nfip_munis.geojson');
let DMG = null; get('data/damage.json').then(d => DMG = d).catch(() => {});
// ---- USGS Ida high-water marks (Chester County), with field photos
const idaHwm = get('data/ida_hwms.json');
function hwmPopup(h) {
  const ph = h.ph.slice(0, 2).map(i => `<a href="photos/ida/${i}.jpg" target="_blank" rel="noopener"><img src="photos/ida/${i}.jpg" alt="USGS photo of the high-water mark" loading="lazy"></a>`).join('');
  const diff = h.mod != null && h.elev != null ? (h.mod - h.elev) : null;
  return `<div class="hwmpop">${ph ? `<div class="hph">${ph}</div>` : ''}<b>${esc(h.place || h.stream)}</b>` +
    (h.hag ? `<p class="big">Ida's water stood <b>${h.hag.toFixed(1)} ft</b> above the ground here.</p>` : '') +
    (h.where ? `<p class="fine">${esc(h.where)}</p>` : '') +
    `<table>${h.elev != null ? `<tr><td>Surveyed water level</td><td>${h.elev.toFixed(1)} ft (NAVD88)</td></tr>` : ''}` +
    (diff != null ? `<tr><td>Model, Ida best match</td><td>${h.mod.toFixed(1)} ft (${diff > 0 ? '+' : ''}${diff.toFixed(1)})</td></tr>` : '') +
    `<tr><td>Mark quality</td><td>${esc(h.q)}${h.type ? ', ' + esc(h.type.toLowerCase()) : ''}</td></tr></table>` +
    `<p class="fine">USGS mark ${esc(h.id)}${h.ph.length ? ', photo by USGS field crew, Sept 2021' : ''}. <a href="https://www.sciencebase.gov/catalog/item/63a32236d34e176674f520be" target="_blank" rel="noopener">Data ↗</a></p></div>`;
}
function hwmLayer(small) {
  const g = L.layerGroup();
  idaHwm.then(H => H.forEach(h => L.circleMarker([h.lat, h.lon], {radius: small ? (h.ph.length ? 4 : 3) : (h.ph.length ? 6 : 4), color: '#a3361f', weight: 2, fillColor: h.ph.length ? '#a3361f' : '#fff', fillOpacity: 1})
    .bindPopup(() => hwmPopup(h), {maxWidth: popW(), minWidth: 220}).addTo(g)));
  return g;
}
const hwmLegend = '<span class="mk" style="display:inline-block;width:10px;height:10px;border-radius:50%;background:#a3361f;vertical-align:-1px"></span> USGS Ida high-water mark with photo · <span class="mk" style="display:inline-block;width:8px;height:8px;border-radius:50%;border:2px solid #a3361f;vertical-align:-1px"></span> without';
const projIcon = p => L.divIcon({className: '', iconSize: [16, 16], iconAnchor: [8, 8],
  html: `<div style="width:14px;height:14px;border-radius:50%;background:${PSTAT[p.status]};border:2px ${p.approx ? 'dashed' : 'solid'} #fff;box-shadow:0 0 0 1px #444"></div>`});
const projHtml = (p, inline) => (inline ? '' : `<span class="chip" style="background:${PSTAT[p.status]}">${p.status}</span><b>${esc(p.name)}</b>`) +
  `<div class="fine">${esc(p.type)} · ${esc(p.muni)}${p.stream && p.stream !== '—' ? ' · ' + esc(p.stream) : ''}<br>${esc(p.year || '')}${p.lead && p.lead !== '—' ? ' · ' + esc(p.lead) : ''}</div>` +
  (p.cost ? `<div style="margin:4px 0"><b>${money(p.cost)}</b>${p.funding ? ' · ' + esc(p.funding) : ''}</div>` : (p.funding ? `<div class="fine">${esc(p.funding)}</div>` : '')) +
  (p.priority ? `<div class="fine">Flood Study priority: <b>${p.priority}</b></div>` : '') +
  `<p style="margin:6px 0">${esc(p.summary)}</p>` + (p.model ? `<p style="margin:6px 0"><b>Our models:</b> ${esc(p.model)}</p>` : '') +
  (p.approx ? `<div class="fine">Map location approximate.</div>` : '') + (p.source ? `<a href="${p.source}" target="_blank" rel="noopener">Source ↗</a>` : '');
const claimColor = v => v >= 3e6 ? '#7a2615' : v >= 1e6 ? '#b5472b' : v >= 4e5 ? '#df7a52' : v >= 1e5 ? '#f2b89c' : v > 0 ? '#fbe8de' : '#ffffff';
const nfipLayer = fc => L.geoJSON(fc, {style: f => ({color: '#8b97a3', weight: .7, fillColor: claimColor(f.properties.paid), fillOpacity: .8}),
  onEachFeature: (f, l) => { const p = f.properties;
    l.bindPopup(`<b>${esc(p.name)} ${esc(p.type)}</b><br>Flood-insurance claims since 1978: <b>${p.claims}</b> (${money(p.paid) || '$0'})<br>Ida (Sept 2021): ${p.ida_claims} claims (${money(p.ida_paid) || '$0'})<br>Repeatedly flooded properties: <b>${p.rl}</b>${p.srl ? ` (${p.srl} severe)` : ''}, ${p.rl_mitigated} marked mitigated` +
      (Object.keys(p.top_years || {}).length ? `<br><span class="fine">Most claims: ${Object.entries(p.top_years).map(([y, n]) => `${y} (${n})`).join(', ')}</span>` : '') +
      `<div class="fine">FEMA NFIP, insured losses only.</div>`); }});
const nfipLegend = () => `<b>Flood-insurance payouts since 1978</b><br>` + [[3e6, '$3M+'], [1e6, '$1–3M'], [4e5, '$400k–1M'], [1e5, '$100–400k'], [1, 'under $100k'], [0, 'none']].map(([v, t]) => `<span class="sw" style="background:${claimColor(v)};display:inline-block;width:12px;height:10px;margin-right:5px;border:1px solid #ccc"></span>${t}`).join('<br>');
const statusLegend = sts => sts.map(s => `<span style="display:inline-block;width:11px;height:11px;border-radius:50%;background:${PSTAT[s]};margin-right:5px;vertical-align:-1px"></span>${s}`).join('<br>');

// =================================================================== story
function initStory() {
  drawStaff(); initFloodBand();
  const map = window._mapS = L.map('mapS', {scrollWheelZoom: false}).setView([39.98, -75.72], 10);
  base().forEach(l => l.addTo(map));
  Promise.all([get('data/models.geojson'), get('data/usgs_gauges.geojson'), get('data/county_outline.geojson'), nfip, projects, get('results/mary_footprint.geojson').catch(() => null)])
  .then(([models, usgs, county, nf, pr, mary]) => {
    const bw = models.features.filter(f => ['M01', 'M02', 'M03', 'M04', 'M05', 'M12'].includes(f.properties.model_id));
    const outlines = L.geoJSON({type: 'FeatureCollection', features: bw}, {style: {color: '#1d5c73', weight: 2, fillColor: '#1d5c73', fillOpacity: .05}, interactive: false});
    const countyL = L.geoJSON(county, {style: {color: '#111', weight: 2.5, fill: false}, interactive: false});
    const bwB = outlines.getBounds();
    const gauges = L.layerGroup();
    GAUGES.filter(g => g[7]).forEach(g => L.circleMarker([g[2], g[3]], {radius: 7 + g[7] / 8000, color: '#fff', weight: 2, fillColor: '#13263a', fillOpacity: .95})
      .bindTooltip(`${g[1]}<br><b>Ida peak ${g[7].toLocaleString()} cfs</b>`, {direction: 'right', permanent: !isPhone()}).addTo(gauges));
    const town = (ll, t) => L.marker(ll, {interactive: false, icon: L.divIcon({className: '', html: `<div style="font:700 13px system-ui;color:#13243b;text-shadow:0 0 3px #fff,0 0 3px #fff;white-space:nowrap">${t}</div>`})});
    const towns = L.layerGroup([town([40.0086, -75.703], 'Downingtown'), town([39.9832, -75.8238], 'Coatesville'), town([39.8705, -75.5935], 'Chadds Ford'), town([39.9606, -75.6055], 'West Chester')]);
    const nfL = nfipLayer(nf);
    const P = pr.items.filter(p => p.lat != null);
    const projLayer = f => L.layerGroup(P.filter(f).map(p => L.marker([p.lat, p.lon], {icon: projIcon(p)}).bindPopup(projHtml(p), {maxWidth: popW()})));
    const bridges = projLayer(p => p.status === 'Recommended' && p.type === 'Bridge / culvert' || p.id.startsWith('DAM') || p.id === 'FS-BARN');
    const recs = projLayer(p => ['Recommended', 'Further study', 'Applied'].includes(p.status));
    const since = projLayer(p => ['Complete', 'Underway', 'Funded', 'Applied'].includes(p.status));
    const depthL = plan => { const g = L.layerGroup(); results.then(() => depthLayers(plan, Object.values(R.runs).filter(r => r.plan === plan), .85).forEach(l => l.addTo(g))); return g; };
    const ida = depthL('p19w'), q100 = depthL('p17');
    const dtag = (h, k) => { const d = h[7] - h[3], ok = Math.abs(d) <= 1, left = k === 1;
      return L.marker([h[1], h[2]], {icon: L.divIcon({className: 'dtagm', iconSize: [10, 10], iconAnchor: [5, 5], html: `<span class="dtag ${ok ? 'ok' : 'off'}${left ? ' l' : ''}"><i style="background:${ok ? '#2f6b4f' : '#b7862b'}"></i><b>${d > 0 ? '+' : d < 0 ? '−' : ''}${Math.abs(d).toFixed(1)}</b></span>`})})
        .bindPopup(`<b>${esc(h[0])}</b><br>USGS mark ${esc(h[4])}<br>Ida mark ${h[3].toFixed(1)} ft · model ${h[7].toFixed(1)} ft (NAVD88)<br><b>${d > 0 ? 'Model ' + d.toFixed(1) + ' ft high' : d < 0 ? 'Model ' + (-d).toFixed(1) + ' ft low' : 'Exact'}</b>`, {maxWidth: popW()}); };
    const hwm = L.layerGroup(HWM.map((h, k) => dtag(h, k)));
    drawHwmPlot(); drawSince(P); drawScore($('stScore'), P, true);
    // night replay
    const night = L.layerGroup(); let nT = null, nI = 0, nF = [], nOv = null; const clock = L.control({position: 'topright'});
    clock.onAdd = () => { const d = L.DomUtil.create('div', 'nclock'); d.id = 'nMapClock'; return d; };
    const nShow = i => { if (!nF.length) return; nI = (i + nF.length) % nF.length; const f = nF[nI];
      nOv.setUrl('results/anim/' + f.f); $('nClock').textContent = f.label; $('nScrub').value = nI; const c = $('nMapClock'); if (c) c.innerHTML = `<b>${f.label}</b><span>Sept 1–2, 2021</span>`; };
    const nPlay = on => { clearInterval(nT); nT = null; $('nPlay').textContent = on ? '❚❚' : '▶'; $('nPlay').setAttribute('aria-label', on ? 'Pause' : 'Play'); if (on) nT = setInterval(() => nShow(nI + 1), 750); };
    get('results/anim/ida.json').then(a => { nF = a.frames; nOv = L.imageOverlay('results/anim/' + nF[0].f, a.bounds, {opacity: .9, interactive: false}).addTo(night);
      nF.forEach(f => { const im = new Image(); im.src = 'results/anim/' + f.f; }); $('nScrub').max = nF.length - 1;
      $('nScrub').oninput = e => { nPlay(false); nShow(+e.target.value); }; $('nPlay').onclick = () => nPlay(!nT); });
    const maryO = mary ? L.geoJSON(mary, {style: {color: '#4b3f8f', weight: 2.5, dashArray: '4 3', fill: false}, interactive: false}) : L.layerGroup();
    const maryD = L.layerGroup(); get('results/mary_diff.json').then(m => L.imageOverlay('results/img/mary_diff_p17.png', m.bounds, {opacity: .9, interactive: false}).addTo(maryD));
    const maryL = mary ? L.geoJSON(mary, {style: {color: '#4b3f8f', weight: 2, fillColor: '#7a68b8', fillOpacity: .4}}).bindTooltip('Mary Street floodplain cut (tested)') : L.layerGroup();
    const V = {
      ida: {layers: [outlines, towns, hwmLayer(true), gauges], fit: bwB, leg: '<b>Ida peak flows</b> at USGS river gauges (cubic feet per second)<br><span style="color:#1d5c73">▭</span> Brandywine above Chadds Ford<br>' + hwmLegend},
      night: {layers: [night], fit: L.latLngBounds([[39.993, -75.726], [40.041, -75.692]]), leg: '<b>Modeled Ida flood, hour by hour</b><br>' + [['#c6dbef', '0.5–1 ft'], ['#9ecae1', '1–2 ft'], ['#6baed6', '2–4 ft'], ['#3182bd', '4–8 ft'], ['#08519c', '8–12 ft'], ['#08306b', 'over 12 ft']].map(([c, l]) => `<span style="display:inline-block;width:12px;height:10px;background:${c};margin-right:5px"></span>${l}`).join('<br>'), on: () => { clock.addTo(map); nShow(0); nPlay(true); }, off: () => { nPlay(false); clock.remove(); }},
      history: {layers: [nfL, countyL], fit: countyL.getBounds(), leg: nfipLegend()},
      why: {layers: [outlines, q100, bridges, towns], fit: bwB, leg: '<b>Modeled 100-year flood</b> (blue) and the Flood Study\'s priority crossings and dams<br>' + statusLegend(['Complete', 'Recommended'])},
      plan: {layers: [outlines, recs, towns], fit: bwB, leg: '<b>Flood Study recommendations</b><br>' + statusLegend(['Recommended', 'Further study', 'Applied'])},
      since: {layers: [countyL, since, towns], fit: countyL.getBounds(), leg: '<b>Done, under way or funded</b><br>' + statusLegend(['Complete', 'Underway', 'Funded', 'Applied'])},
      models: {layers: [ida, maryL, hwm], fit: L.latLngBounds([[39.993, -75.722], [40.041, -75.692]]), leg: '<b>Modeled Ida flood, Downingtown</b> (darker = deeper)<br><span class="dtag ok" style="position:static;display:inline-flex"><i style="background:#2f6b4f"></i><b>+0.5</b></span> model within 1 ft of the USGS mark (ft)<br><span class="dtag off" style="position:static;display:inline-flex"><i style="background:#b7862b"></i><b>−1.4</b></span> more than 1 ft off<br><span style="color:#4b3f8f">■</span> Mary Street cut (tested)'},
      mary: {layers: [maryD, maryO], fit: L.latLngBounds([[40.0005, -75.727], [40.0125, -75.703]]), leg: '<b>Mary Street floodplain cut, 100-year storm</b><br>Water lower with the project:<br>' + [['#a0d2b4', '0.1–0.5 ft'], ['#50aa82', '0.5–1 ft'], ['#1a8064', '1–1.5 ft'], ['#005a46', 'over 1.5 ft']].map(([c, l]) => `<span style="display:inline-block;width:12px;height:10px;background:${c};margin-right:5px"></span>${l}`).join('<br>') + '<br><span style="display:inline-block;width:12px;height:10px;background:#bed7eb;margin-right:5px"></span>rest of the 100-year flood<br><span style="color:#4b3f8f">■</span> the cut'},
      next: {layers: [outlines, ida, since, recs], fit: bwB, leg: '<b>Modeled Ida flood</b> (blue) with projects done, under way and recommended<br>' + statusLegend(['Complete', 'Underway', 'Funded', 'Applied', 'Recommended', 'Further study'])}};
    let cur = null; const on = new Set();
    const setV = k => { if (k === cur || !V[k]) return; if (cur && V[cur].off) V[cur].off(); cur = k; const v = V[k]; if (v.on) setTimeout(v.on, 50);
      on.forEach(l => { if (!v.layers.includes(l)) { map.removeLayer(l); on.delete(l); } });
      v.layers.forEach(l => { if (!on.has(l)) { l.addTo(map); on.add(l); } });
      map.flyToBounds(v.fit, {padding: [20, 20], duration: .8, maxZoom: 14}); $('sLeg').innerHTML = `<div class="lh" onclick="this.parentNode.classList.toggle('open')">Legend <span>▾</span></div><div class="lb">${v.leg}</div>`;
      document.querySelectorAll('.chap').forEach(c => c.classList.toggle('on', c.dataset.v === k)); };
    const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) setV(e.target.dataset.v); }), {rootMargin: isPhone() ? '-45% 0px -45% 0px' : '-40% 0px -50% 0px'});
    document.querySelectorAll('.chap').forEach(c => io.observe(c));
    setV('ida');
  });
}




// ---- Flood Study scorecard: what has happened to the 2025 recommendations
const IDA = new Date('2021-09-01T20:00:00-04:00'), STUDY = new Date('2025-04-23T12:00:00-04:00'), CHECKED = 'November 28, 2026';
const SC = [['Complete', 'Done'], ['Underway', 'Under way'], ['Funded', 'Funded'], ['Applied', 'Applied for'], ['Further study', 'Still being studied'], ['Recommended', 'No funding or timetable found']];
function drawScore(el, P, compact) {
  if (!el) return;
  const R = P.filter(p => (p.id.startsWith('FS-') && p.status !== 'Not recommended') || p.id === 'CF-DAM');
  const n = s => R.filter(p => p.status === s).length, days = d => Math.floor((Date.now() - d) / 864e5);
  const moving = n('Complete') + n('Underway') + n('Funded');
  const bar = SC.map(([s, l]) => n(s) ? `<span style="flex:${n(s)};background:${s === 'Recommended' ? '#c8ced4' : PSTAT[s]}" title="${l}: ${n(s)}"></span>` : '').join('');
  const leg = SC.map(([s, l]) => n(s) ? `<li><i style="background:${s === 'Recommended' ? '#c8ced4' : PSTAT[s]}"></i><b>${n(s)}</b> ${l}</li>` : '').join('');
  const hi = R.filter(p => p.priority === 'High').map(p => `<li><span class="chip" style="background:${p.status === 'Recommended' ? '#8b97a3' : PSTAT[p.status]}">${p.status === 'Recommended' ? 'No funding found' : p.status}</span>${esc(p.name)}</li>`).join('');
  el.innerHTML = `<div class="sc-top"><div><b>${days(IDA).toLocaleString()}</b><span>days since Ida</span></div><div><b>${days(STUDY).toLocaleString()}</b><span>days since the Flood Study</span></div><div><b>${moving} of ${R.length}</b><span>recommendations done, under way or funded</span></div></div>` +
    `<div class="sc-bar">${bar}</div><ul class="sc-leg">${leg}</ul>` +
    (compact ? '' : `<div class="sc-hi"><b>High-priority projects</b><ul>${hi}</ul></div>`) +
    `<p class="fine">The 2025 Flood Study's recommended projects in Pennsylvania, tracked from public records. The Inquirer reports a second recommended dam removal is also done; it isn't listed separately here. Last checked ${CHECKED}. Know of a change? <a href="https://github.com/scott-jeffers/exton-stormwater/issues/new?title=Project%20status%20update" target="_blank" rel="noopener">Tell us</a>.</p>`;
}

// spending since Ida, for the story
const SHORT = {MUSEUM: 'Brandywine Museum flood-proofing', 'DTN-BUY1': 'Downingtown buyouts, round 1', 'DTN-BUY2': 'Downingtown buyouts, round 2', 'DTN-RFP': 'Downingtown flood study', 'DTN-LSA': 'Beaver Creek / Mary St work', 'COA-GIB': 'Gibbons Run culvert, Coatesville', 'WIL-DIV': 'Willistown diversion', 'MOD-REC': 'Modena reconstruction', 'TRE-SW': 'Tredyffrin Crabby Creek retrofit'};
function drawSince(P) {
  const el = $('sinceChart'); if (!el) return;
  const rows = P.filter(p => p.cost && ['Complete', 'Underway', 'Funded', 'Applied'].includes(p.status) && /202[1-9]/.test(p.year || '') && !/20(0|1)\d/.test(p.year || '')).sort((a, b) => b.cost - a.cost);
  const W = plotW(), rh = 24, L0 = 190, R0 = 60, LX = Math.min(L0, W - 270), H = rows.length * rh + 22, mx = Math.max(...rows.map(r => r.cost));
  const xs = v => L0 + (W - L0 - R0) * v / mx;
  let g = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Dollars for flood work since Ida by project">`;
  rows.forEach((r, i) => { const y = i * rh + 4, nm = SHORT[r.id] || r.name.split(/[,(]/)[0].trim();
    g += `<g><title>${esc(r.name)} · ${esc(r.status)} · ${money(r.cost)}</title><text x="${L0 - 8}" y="${y + 15}" text-anchor="end" font-size="11.5" fill="#13263a">${esc(nm.length > 30 ? nm.slice(0, 29) + '…' : nm)}</text>` +
      `<rect x="${L0}" y="${y + 3}" width="${Math.max(2, xs(r.cost) - L0)}" height="${rh - 8}" rx="2" fill="${PSTAT[r.status]}"/>` +
      `<text x="${xs(r.cost) + 6}" y="${y + 15}" font-size="11.5" fill="#5d6c78">${money(r.cost)}</text></g>`; });
  const lg = ['Underway', 'Funded', 'Applied'].map((s, i) => `<rect x="${LX + i * 92}" y="${H - 12}" width="10" height="10" rx="2" fill="${PSTAT[s]}"/><text x="${LX + i * 92 + 14}" y="${H - 3}" font-size="11" fill="#5d6c78">${s}</text>`).join('');
  el.innerHTML = g + lg + '</svg>';
}

// model-minus-mark strip for the story
function drawHwmPlot() {
  const el = $('hwmPlot'); if (!el) return;
  const H = HWM.slice(0, 12), W = plotW(), Ht = 150, L0 = 34, R0 = 10, T = 10, B = 26;
  const x = i => L0 + i * (W - L0 - R0) / (H.length - 1), y = v => T + (2.5 - v) * (Ht - T - B) / 5;
  let g = `<svg viewBox="0 0 ${W} ${Ht}" role="img" aria-label="Model minus surveyed high-water mark at 12 USGS marks">`;
  g += `<rect x="${L0}" y="${y(1)}" width="${W - L0 - R0}" height="${y(-1) - y(1)}" fill="#2f6b4f" opacity=".09"/>`;
  [-2, -1, 0, 1, 2].forEach(v => g += `<line x1="${L0}" x2="${W - R0}" y1="${y(v)}" y2="${y(v)}" stroke="${v ? '#e3e7eb' : '#9aa6b1'}" stroke-width="1"/><text x="${L0 - 6}" y="${y(v) + 4}" text-anchor="end" font-size="11" fill="#5d6c78">${v > 0 ? '+' + v : v < 0 ? '−' + (-v) : 0}</text>`);
  H.forEach((h, i) => { const d = h[7] - h[3], ok = Math.abs(d) <= 1;
    g += `<line x1="${x(i)}" x2="${x(i)}" y1="${y(0)}" y2="${y(d)}" stroke="${ok ? '#2f6b4f' : '#b7862b'}" stroke-width="2"/><circle cx="${x(i)}" cy="${y(d)}" r="5" fill="${ok ? '#2f6b4f' : '#b7862b'}"><title>${h[0]}: ${d > 0 ? '+' : ''}${d.toFixed(1)} ft</title></circle>`; });
  g += `<text x="${L0}" y="${Ht - 6}" font-size="11" fill="#5d6c78">Rte 322</text><text x="${(x(4) + x(8)) / 2}" y="${Ht - 6}" font-size="11" fill="#5d6c78" text-anchor="middle">downtown bridges</text><text x="${W - R0}" y="${Ht - 6}" font-size="11" fill="#5d6c78" text-anchor="end">Dowlin Forge</text></svg>`;
  el.innerHTML = g;
}

// =================================================================== projects
function initProjects() {
  const map = window._mapPr = L.map('mapPr').setView([39.98, -75.72], 10);
  base().forEach(l => l.addTo(map));
  get('data/county_outline.geojson').then(c => L.geoJSON(c, {style: {color: '#111', weight: 2.5, fill: false}, interactive: false}).addTo(map));
  projects.then(pr => {
    const P = pr.items, mk = {}; drawScore($('prScore'), P);
    P.forEach(p => { if (p.lat == null) return; mk[p.id] = L.marker([p.lat, p.lon], {icon: projIcon(p)}).bindPopup(projHtml(p), {maxWidth: popW()}).addTo(map); });
    const cnt = s => P.filter(p => s.includes(p.status)).length;
    const funded = P.filter(p => ['Complete', 'Underway', 'Funded'].includes(p.status) && p.cost).reduce((a, p) => a + p.cost, 0);
    $('prKpis').innerHTML = `<div><b>${cnt(['Complete', 'Underway', 'Funded'])}</b><span>done, under way or funded</span></div><div><b>${cnt(['Applied', 'Recommended', 'Further study'])}</b><span>applied for or recommended</span></div><div><b>${money(funded)}</b><span>cost of work done, under way or funded (where known)</span></div>`;
    let fs = 'All', ft = 'All', q = '';
    const chips = (id, vals, cur, set) => { $(id).innerHTML = ['All', ...vals].map(v => `<button data-v="${v}" class="${v === cur ? 'on' : ''}">${v}</button>`).join('');
      $(id).querySelectorAll('button').forEach(b => b.onclick = () => { set(b.dataset.v); $(id).querySelectorAll('button').forEach(x => x.classList.toggle('on', x === b)); render(); }); };
    chips('prS', Object.keys(PSTAT), fs, v => fs = v);
    chips('prT', [...new Set(P.map(p => p.type))].sort(), ft, v => ft = v);
    $('prQ').oninput = e => { q = e.target.value.toLowerCase(); render(); };
    const order = Object.keys(PSTAT);
    function render() {
      const L2 = P.filter(p => (fs === 'All' || p.status === fs) && (ft === 'All' || p.type === ft) && (!q || JSON.stringify(p).toLowerCase().includes(q)))
        .sort((a, b) => order.indexOf(a.status) - order.indexOf(b.status) || (b.cost || 0) - (a.cost || 0));
      Object.entries(mk).forEach(([id, m]) => { const show = L2.some(p => p.id === id); if (show && !map.hasLayer(m)) m.addTo(map); if (!show && map.hasLayer(m)) map.removeLayer(m); });
      $('prList').innerHTML = L2.map(p => `<div class="prj" data-id="${p.id}"><span class="chip" style="background:${PSTAT[p.status]}">${p.status}</span><span class="t">${esc(p.name)}</span>` +
        `<div class="m">${esc(p.type)} · ${esc(p.muni)}${p.cost ? ' · ' + money(p.cost) : ''}${p.priority ? ' · ' + p.priority + ' priority' : ''}${p.model ? ' · <b>modeled</b>' : ''}${p.lat == null ? ' · no map point' : p.approx ? ' · ◌' : ''}</div></div>`).join('') || '<p class="fine">No projects match.</p>';
      $('prList').querySelectorAll('.prj').forEach(el => el.onclick = () => { const p = P.find(x => x.id === el.dataset.id), m = mk[p.id];
        document.querySelectorAll('.prj').forEach(e => e.classList.toggle('sel', e === el));
        if (isPhone()) {  // phones: details inline under the item; the map just centres on it
          document.querySelectorAll('.prj .det').forEach(d => d.remove());
          if (el.classList.contains('open')) { el.classList.remove('open'); return; }
          document.querySelectorAll('.prj.open').forEach(e => e.classList.remove('open'));
          el.classList.add('open'); el.insertAdjacentHTML('beforeend', `<div class="det">${projHtml(p, true)}</div>`);
          el.querySelectorAll('.det a').forEach(a => a.onclick = ev => ev.stopPropagation());
          if (m) { map.closePopup(); map.setView(m.getLatLng(), Math.max(map.getZoom(), 13)); }
          return; }
        if (m) { map.setView(m.getLatLng(), Math.max(map.getZoom(), 13)); m.openPopup(); } else L.popup({maxWidth: popW()}).setLatLng(map.getCenter()).setContent(projHtml(p)).openOn(map); });
    }
    render();
    window._openProject = id => { const el = document.querySelector(`.prj[data-id="${id}"]`); if (el) { el.scrollIntoView({block: 'center'}); el.click(); } };
    const want = sessionStorage.getItem('openProject'); if (want) { sessionStorage.removeItem('openProject'); setTimeout(() => window._openProject(want), 300); }
    const lg = L.control({position: 'bottomright'}); lg.onAdd = () => { const d = L.DomUtil.create('div', 'legend'); d.innerHTML = statusLegend(Object.keys(PSTAT)) + '<br><span class="fine">dashed ring = approximate</span>'; return d; }; lg.addTo(map);
  });
}

// =================================================================== library
function initLibrary() {
  const LT = {Study: '#0f5f8c', Plan: '#2e7d32', RFP: '#b45309', Grant: '#8e5cd9', Report: '#475569', News: '#be123c', Data: '#0891b2', Model: '#13243b', Dashboard: '#ea580c'};
  get('data/library.json').then(lib => {
    const I = lib.items; let t = 'All', q = '';
    $('libT').innerHTML = ['All', ...Object.keys(LT).filter(k => I.some(x => x.type === k))].map(v => `<button data-v="${v}" class="${v === 'All' ? 'on' : ''}">${v}${v === 'All' ? '' : ' (' + I.filter(x => x.type === v).length + ')'}</button>`).join('');
    $('libT').querySelectorAll('button').forEach(b => b.onclick = () => { t = b.dataset.v; $('libT').querySelectorAll('button').forEach(x => x.classList.toggle('on', x === b)); render(); });
    $('libQ').oninput = e => { q = e.target.value.toLowerCase(); render(); };
    const order = Object.keys(LT);
    function render() {
      const L2 = I.filter(x => (t === 'All' || x.type === t) && (!q || JSON.stringify(x).toLowerCase().includes(q)))
        .sort((a, b) => order.indexOf(a.type) - order.indexOf(b.type) || String(b.date).localeCompare(String(a.date)));
      $('libN').textContent = `${L2.length} of ${I.length} items`;
      $('libList').innerHTML = L2.map(x => `<div class="lib"><span class="chip" style="background:${LT[x.type] || '#555'}">${x.type}</span>` +
        `<a class="ti" href="${x.url}" target="_blank" rel="noopener">${esc(x.title)} ↗</a><div class="m">${esc(x.org)}${x.date ? ' · ' + esc(x.date) : ''}${x.status ? ' · ' + esc(x.status) : ''}</div>` +
        `${x.summary ? `<p>${esc(x.summary)}</p>` : ''}</div>`).join('');
    }
    render();
  });
}



// =================================================================== front-page flood map
function initFloodBand() {
  const phone = isPhone();
  const map = window._mapF = L.map('mapF', {scrollWheelZoom: false, dragging: !phone, touchZoom: !phone, doubleClickZoom: !phone, tap: !phone, zoomControl: !phone}).setView([40.003, -75.715], 13);
  const BM = basemaps(); BM['Light gray'].addTo(map);
  const box = document.querySelector('.fbmap'), bar = document.querySelector('.fb-bar'), barHome = bar.parentNode;
  const live = () => { box.classList.add('live'); ['dragging', 'touchZoom', 'doubleClickZoom', 'scrollWheelZoom'].forEach(k => map[k].enable()); };
  $('fbAct').onclick = live;
  const NAMES = {p19w: 'Hurricane Ida, 2021', p17: '100-year storm', p03: '10-year storm'};
  let ov = [], cur = 'p19w'; const hw = hwmSmart(map); hw.addTo(map);
  const fema = femaLayer();
  const depth = L.layerGroup().addTo(map);
  L.control.layers(BM, {'Modeled flood depth': depth, 'USGS Ida high-water marks (photos)': hw, 'FEMA flood zones <span class="fz"><i style="background:#00aad7"></i>100-yr <i style="background:#f09128"></i>500-yr <i class="fw"></i>floodway</span>': fema}, {position: 'topright', collapsed: isPhone()}).addTo(map);
  // full screen
  const FS = L.control({position: 'topleft'});
  FS.onAdd = () => { const b = L.DomUtil.create('button', 'fsbtn'); b.type = 'button'; b.title = 'Full screen'; b.setAttribute('aria-label', 'Full screen map'); b.innerHTML = '<svg viewBox="0 0 16 16" width="15" height="15"><path d="M1 6V1h5M10 1h5v5M15 10v5h-5M6 15H1v-5" fill="none" stroke="currentColor" stroke-width="1.8"/></svg><span>Full screen</span>';
    L.DomEvent.disableClickPropagation(b); b.onclick = () => setFS(!box.classList.contains('fs')); return b; };
  const fsLabel = on => { const s = box.querySelector('.fsbtn span'); if (s) s.textContent = on ? 'Exit full screen' : 'Full screen'; };
  FS.addTo(map);
  const setFS = on => { fsLabel(on); box.classList.toggle('fs', on); document.body.classList.toggle('fs-open', on);
    if (on) { box.prepend(bar); live(); if (box.requestFullscreen && !isPhone()) box.requestFullscreen().catch(() => {}); }
    else { barHome.insertBefore(bar, box); if (document.fullscreenElement) document.exitFullscreen().catch(() => {}); }
    setTimeout(() => map.invalidateSize(), 120); };
  document.addEventListener('fullscreenchange', () => { if (!document.fullscreenElement && box.classList.contains('fs')) setFS(false); });
  document.addEventListener('keydown', e => { if (e.key === 'Escape' && box.classList.contains('fs')) setFS(false); });
  const draw = s => { cur = s; depth.clearLayers(); ov = [];
    const rs = Object.values(R.runs).filter(r => r.plan === s);
    depthLayers(s, rs, .9).forEach(l => ov.push(l.addTo(depth)));
    $('fbCov').textContent = `${NAMES[s]}: ${rs.map(r => MODELNAME[r.model]).join(', ')}.` + ' Red dots are surveyed USGS Ida high-water marks; zoom in to see their photos, or tap one. Use ⤢ for full screen and the layers button to change the basemap.';
    document.querySelectorAll('.seg button').forEach(b => b.setAttribute('aria-pressed', b.dataset.s === s)); };
  document.querySelectorAll('.seg button').forEach(b => b.onclick = () => draw(b.dataset.s));
  results.then(() => draw('p19w'));
  map.on('click', e => { const {lat, lng} = e.latlng;
    loadLookup().then(() => { const d = k => lookupDepth(k, lat, lng);
      L.popup({maxWidth: popW()}).setLatLng(e.latlng).setContent(`<div class="fbpop"><b>Modeled flood depth here</b><table>` +
        [['p19w', 'Ida, 2021'], ['p17', '100-year storm'], ['p03', '10-year storm']].map(([k, n]) => `<tr><td>${n}</td><td>${depthChip(d(k))}</td></tr>`).join('') +
        `</table><a href="#places/@${lat.toFixed(5)},${lng.toFixed(5)}">FEMA zone and details</a></div>`).openOn(map); }); });
  const showAt = ll => { map.fire('click', {latlng: ll}); };
  $('fbF').onsubmit = e => { e.preventDefault(); const q = $('fbQ').value.trim(); if (!q) return;
    if (!box.classList.contains('fs')) { sessionStorage.setItem('geoQ', q); location.hash = 'places'; if (window._runGeo) window._runGeo(); return; }
    fetch('https://geocode.arcgis.com/arcgis/rest/services/World/GeocodeServer/findAddressCandidates?f=json&maxLocations=1&outFields=Match_addr&searchExtent=-76.2,39.7,-75.3,40.3&SingleLine=' + encodeURIComponent(q))
      .then(r => r.json()).then(j => { const c = j.candidates && j.candidates[0]; if (!c) { $('fbQ').value = ''; $('fbQ').placeholder = 'Address not found, try again'; return; }
        const ll = L.latLng(c.location.y, c.location.x); map.setView(ll, 17); setTimeout(() => showAt(ll), 400); }).catch(() => {}); };
}

// =================================================================== hero: Chadds Ford gauge staff
function drawStaff() {
  const svg = $('staff'); if (!svg || svg.childNodes.length) return;
  // NWS-listed highest crests at Chadds Ford (ft) and flood categories
  const C = [['Sept 2, 2021 · Ida', 21.04], ['Sept 17, 1999 · Floyd', 17.15], ['Jan 26, 1978', 14.11], ['Sept 15, 2003', 13.74], ['Sept 29, 2004', 13.62], ['June 28, 2006', 13.33], ['Oct 19, 1996', 13.31], ['Oct 1, 2010', 12.90], ['Jan 10, 2024', 12.84]];
  const top = 40, bot = 440, max = 22, y = v => bot - v / max * (bot - top), X = 78, W = 26;
  let g = '';
  [[9, 11, '#f2b89c', 'Minor'], [11, 13, '#df7a52', 'Moderate'], [13, 22, '#c4664a', 'Major']].forEach(([a, b, c, t]) =>
    g += `<rect x="${X}" y="${y(b)}" width="${W}" height="${y(a) - y(b)}" fill="${c}" opacity=".9"/><text x="${X - 8}" y="${(y(a) + y(b)) / 2 + 4}" text-anchor="end" font-size="11" fill="#5d6c78">${t}</text>`);
  g += `<rect x="${X}" y="${y(9)}" width="${W}" height="${y(0) - y(9)}" fill="#eef1f4"/>`;
  for (let v = 0; v <= 22; v++) { const yy = y(v), long = v % 5 === 0;
    g += `<line x1="${X + W}" x2="${X + W + (long ? 10 : 5)}" y1="${yy}" y2="${yy}" stroke="#13263a" stroke-width="${long ? 1.3 : .8}"/>`;
    if (long) g += `<text x="${X + W + 13}" y="${yy + 4}" font-size="11" fill="#13263a">${v} ft</text>`; }
  g += `<rect x="${X}" y="${top}" width="${W}" height="${bot - top}" fill="none" stroke="#13263a" stroke-width="1.4"/>`;
  // water up to Ida
  g += `<rect x="${X + 1}" y="${y(21.04)}" width="${W - 2}" height="${y(0) - y(21.04)}" fill="#1f6fa8" opacity=".22"/>`;
  const lab = [[0, 0], [1, 0], [2, -6]];  // record, Floyd, 1978 (nudged up to clear the cluster below)
  lab.forEach(([i, dy]) => { const [t, v] = C[i], yy = y(v), ida = i === 0;
    g += `<line x1="${X - 2}" x2="${X + W + 2}" y1="${yy}" y2="${yy}" stroke="${ida ? '#a3361f' : '#13263a'}" stroke-width="${ida ? 3 : 1.6}"/>` +
      `<line x1="${X + W + 2}" x2="172" y1="${yy}" y2="${yy + dy}" stroke="${ida ? '#a3361f' : '#8b97a3'}" stroke-width="1" stroke-dasharray="${ida ? '' : '2 3'}"/>` +
      `<text x="176" y="${yy + dy + 4}" font-size="${ida ? 15 : 12.5}" font-weight="${ida ? 700 : 600}" fill="${ida ? '#a3361f' : '#13263a'}" font-family="IBM Plex Serif, Georgia, serif">${v.toFixed(1)} ft</text>` +
      `<text x="176" y="${yy + dy + 18}" font-size="11" fill="#5d6c78">${t}</text>`; });
  C.slice(3).forEach(([t, v]) => g += `<line x1="${X - 2}" x2="${X + W + 2}" y1="${y(v)}" y2="${y(v)}" stroke="#13263a" stroke-width="1"/>`);
  const yc = y(13.2);
  g += `<path d="M${X + W + 4} ${y(13.74)} h6 v${y(12.84) - y(13.74)} h-6 M${X + W + 10} ${yc} H172" fill="none" stroke="#8b97a3" stroke-width="1"/>` +
    `<text x="176" y="${yc + 14}" font-size="11.5" font-weight="600" fill="#13263a">Six more floods, 12.8–13.7 ft</text><text x="176" y="${yc + 28}" font-size="11" fill="#5d6c78">1996, 2003, 2004, 2006,</text><text x="176" y="${yc + 42}" font-size="11" fill="#5d6c78">2010 and 2024</text>`;
  svg.innerHTML = g;
}

// =================================================================== technical
function initTechnical() {
  get('data/changelog.json').then(c => { $('logList').innerHTML = c.items.map(([d, t]) => `<li><time datetime="${d}">${new Date(d + 'T12:00').toLocaleDateString('en-US', {month: 'short', day: 'numeric', year: 'numeric'})}</time><span>${esc(t)}</span></li>`).join(''); });
}

// =================================================================== places
const LOOK = {meta: null, img: {}};
function lookupDepth(storm, lat, lon) {
  const m = LOOK.meta, [[S, W], [N, E]] = m.bounds, [w, h] = m.size;
  if (lat < S || lat > N || lon < W || lon > E) return null;
  const x = Math.floor((lon - W) / (E - W) * w), y = Math.floor((N - lat) / (N - S) * h), d = LOOK.img[storm];
  let best = -1;  // max within ~1 cell to tolerate tiny offsets
  for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) {
    const xx = Math.min(w - 1, Math.max(0, x + dx)), yy = Math.min(h - 1, Math.max(0, y + dy)), i = (yy * w + xx) * 4;
    if (d[i + 3] < 250) continue; best = Math.max(best, d[i]); }
  return best < 0 ? null : best / 10;
}
function loadLookup() {
  if (LOOK.ready) return LOOK.ready;
  return LOOK.ready = get('results/lookup/lookup.json').then(m => { LOOK.meta = m;
    return Promise.all(Object.keys(m.storms).map(k => fetch('results/lookup/' + k + '.png').then(r => r.blob()).then(b => createImageBitmap(b, {colorSpaceConversion: 'none', premultiplyAlpha: 'none'})).then(bm => {
      const c = document.createElement('canvas'); c.width = bm.width; c.height = bm.height; const x = c.getContext('2d', {willReadFrequently: true}); x.drawImage(bm, 0, 0);
      LOOK.img[k] = x.getImageData(0, 0, bm.width, bm.height).data; }))); });
}
const depthChip = d => d == null ? '<span class="fine">not modeled here</span>' : d < 0.5 ? '<span class="depthchip" style="background:#eef1f4;color:#2a3a47">dry</span>' :
  `<span class="depthchip" style="background:${d >= 8 ? '#0b3f6b' : d >= 4 ? '#1f6fa8' : d >= 2 ? '#4f9fd0' : d >= 1 ? '#9ccbe8' : '#d6eaf6'};color:${d >= 2 ? '#fff' : '#13263a'}">${d >= 24.9 ? '25+' : d.toFixed(1)} ft</span>`;
function initPlaces() {
  const map = window._mapPl = L.map('mapPl').setView([39.98, -75.72], 10);
  base().forEach(l => l.addTo(map));
  const ctl = $('ctlPl'), lb = ctl.querySelector('.lbtn');
  lb.onclick = () => { const o = ctl.classList.toggle('open'); lb.setAttribute('aria-expanded', o); };
  const STL = [['p19w', 'Ida 2021 (best match)'], ['p17', '100-year storm'], ['p03', '10-year storm (6-hour)']];
  $('plStorm').innerHTML = STL.map(([k, n]) => `<option value="${k}">${n}</option>`).join('');
  const fema = femaLayer();
  let pin = null, depthOv = [], claimsL = null, projL = L.layerGroup(), muniL = null, byName = {}, sel = null;
  Promise.all([nfip, projects, results, get('data/library.json'), get('data/studies.json'), get('data/usgs_gauges.geojson')]).then(([fc, pr, _r, lib, stud, usgs]) => {
    fc.features.sort((a, b) => a.properties.name.localeCompare(b.properties.name));
    fc.features.forEach(f => byName[f.properties.name] = f);
    claimsL = nfipLayer(fc);
    muniL = L.geoJSON(fc, {style: {color: '#5d6c78', weight: .8, fill: true, fillOpacity: 0}, onEachFeature: (f, l) => l.on('click', e => { L.DomEvent.stopPropagation(e); checkPoint(e.latlng.lat, e.latlng.lng, null); })});
    claimsL.eachLayer(l => { l.off('click'); l.unbindPopup(); l.on('click', e => { L.DomEvent.stopPropagation(e); checkPoint(e.latlng.lat, e.latlng.lng, null); }); });
    pr.items.filter(p => p.lat != null).forEach(p => L.marker([p.lat, p.lon], {icon: projIcon(p)}).bindPopup(projHtml(p), {maxWidth: popW()}).addTo(projL));
    $('muniSel').innerHTML = '<option value="">Choose a municipality…</option>' + fc.features.map(f => `<option>${esc(f.properties.name)}</option>`).join('');
    $('muniSel').onchange = e => { if (e.target.value) location.hash = 'places/' + encodeURIComponent(e.target.value); };
    const theme = () => { const t = document.querySelector('input[name=plTheme]:checked').value;
      [claimsL, muniL].forEach(l => map.hasLayer(l) && map.removeLayer(l)); depthOv.forEach(o => map.removeLayer(o)); depthOv = [];
      if (t === 'claims') { claimsL.addTo(map); $('plLeg').innerHTML = nfipLegend(); }
      else { muniL.addTo(map); $('plLeg').innerHTML = ''; }
      if (t === 'flood') { const p = $('plStorm').value;
        depthLayers(p, Object.values(R.runs).filter(r => r.plan === p), .9).forEach(l => depthOv.push(l.addTo(map)));
        $('plLeg').innerHTML = '<span class="ramp"></span><span class="rl"><span>¼ ft</span><span>2</span><span>4</span><span>8+ ft</span></span><div>Brandywine models only.</div>'; }
      if (sel) sel.bringToFront(); };
    document.querySelectorAll('input[name=plTheme]').forEach(r => r.onchange = theme); $('plStorm').onchange = () => { document.querySelector('input[name=plTheme][value=flood]').checked = true; theme(); };
    $('plProj').onchange = e => e.target.checked ? projL.addTo(map) : map.removeLayer(projL); projL.addTo(map);
    $('plFema').onchange = e => e.target.checked ? fema.addTo(map) : map.removeLayer(fema);
    const plH = hwmLayer(); $('plHwm').onchange = e => e.target.checked ? plH.addTo(map) : map.removeLayer(plH);
    theme();
    map.on('click', e => checkPoint(e.latlng.lat, e.latlng.lng, null));
    $('geoF').onsubmit = e => { e.preventDefault(); const q = $('geoQ').value.trim(); if (!q) return;
      $('locOut').innerHTML = '<p class="fine">Looking up the address…</p>';
      fetch('https://geocode.arcgis.com/arcgis/rest/services/World/GeocodeServer/findAddressCandidates?f=json&maxLocations=1&outFields=Match_addr&searchExtent=-76.2,39.7,-75.3,40.3&SingleLine=' + encodeURIComponent(q))
        .then(r => r.json()).then(j => { const c = j.candidates && j.candidates[0];
          if (!c || c.score < 75) { $('locOut').innerHTML = '<p class="fine">No match for that address. Try adding the town, or tap the map instead.</p>'; return; }
          checkPoint(c.location.y, c.location.x, c.address); })
        .catch(() => { $('locOut').innerHTML = '<p class="fine">The address service did not respond. Tap the map instead.</p>'; }); };
    function muniAt(lat, lon) { let hit = null; muniL.eachLayer(l => { if (!hit && l.getBounds().contains([lat, lon]) && inPoly([lon, lat], l.feature.geometry)) hit = l.feature.properties.name; }); return hit; }
    function checkPoint(lat, lon, label) {
      if (pin) map.removeLayer(pin);
      pin = L.circleMarker([lat, lon], {radius: 8, color: '#fff', weight: 3, fillColor: '#13263a', fillOpacity: 1}).addTo(map);
      if (label) map.setView([lat, lon], Math.max(map.getZoom(), 15));
      if (isPhone()) setTimeout(() => $('locOut').scrollIntoView({behavior: 'smooth', block: 'start'}), 300);
      const mu = muniAt(lat, lon);
      const near = usgs.features.map(f => ({f, d: L.latLng(lat, lon).distanceTo([f.geometry.coordinates[1], f.geometry.coordinates[0]])})).sort((a, b) => a.d - b.d)[0];
      $('locOut').innerHTML = `<div class="loc" aria-live="polite"><h3>${esc(label || `${lat.toFixed(5)}, ${lon.toFixed(5)}`)}</h3><div class="addr">${mu ? esc(mu) : 'Outside Chester County'}${mu ? ` · <a href="#places/${encodeURIComponent(mu)}">${esc(mu)} profile</a>` : ''}</div><div id="locT"><p class="fine">Checking flood maps…</p></div></div>`;
      const femaQ = fetch(`https://hazards.fema.gov/arcgis/rest/services/public/NFHL/MapServer/28/query?geometry=${lon},${lat}&geometryType=esriGeometryPoint&inSR=4326&spatialRel=esriSpatialRelIntersects&outFields=FLD_ZONE,ZONE_SUBTY,SFHA_TF&returnGeometry=false&f=json`).then(r => r.json()).catch(() => null);
      Promise.all([loadLookup(), femaQ]).then(([, fj]) => {
        const a = fj && fj.features && fj.features[0] && fj.features[0].attributes;
        const zone = !fj ? 'FEMA map service did not respond' : !a ? 'Not in a mapped flood zone' : a.SFHA_TF === 'T' ? `<b>Zone ${esc(a.FLD_ZONE)}</b>, the regulatory 100-year floodplain` : a.ZONE_SUBTY && /0\.2/.test(a.ZONE_SUBTY) ? `Zone X (shaded), the 500-year floodplain` : `Zone ${esc(a.FLD_ZONE)}, outside the 100-year floodplain`;
        const d = k => lookupDepth(k, lat, lon), anyModel = ['p03', 'p17', 'p19w'].some(k => d(k) != null), wet = ['p03', 'p17', 'p19w'].some(k => (d(k) || 0) >= 0.5);
        $('locT').innerHTML = `<table><tr><td>FEMA flood map</td><td>${zone}</td></tr>` +
          `<tr><td>Modeled flooding, 10-year storm</td><td>${depthChip(d('p03'))}</td></tr><tr><td>100-year storm</td><td>${depthChip(d('p17'))}</td></tr><tr><td>Ida, 2021</td><td>${depthChip(d('p19w'))}</td></tr>` +
          `<tr><td>Nearest river gauge</td><td>${esc(near.f.properties.name)} (${(near.d / 1609).toFixed(1)} mi) · <a href="${near.f.properties.usgs_page}" target="_blank" rel="noopener">live</a></td></tr></table>` +
          (!anyModel ? '<p class="fine">This spot is outside the Brandywine models so far; the FEMA map is the reference here.</p>' : '') +
          `<p class="fine" style="margin-top:8px">Depths are the deepest modeled water within about 100 ft, from screening models on ${'~60 ft'} grid cells. They show likely problem areas, not a property's flood risk. Not engineering work.</p>` +
          `<ul class="do"><li>${a && a.SFHA_TF === 'T' || wet ? 'Consider flood insurance; most homeowner policies do not cover floods. ' : 'Floods also happen outside mapped flood zones. '}<a href="https://www.floodsmart.gov/" target="_blank" rel="noopener">FloodSmart</a></li>` +
          `<li>Get county alerts: <a href="https://www.readychesco.org/" target="_blank" rel="noopener">ReadyChesCo</a></li><li>Watch rain and rivers live: <a href="../Brandywine/" target="_blank" rel="noopener">Brandywine Flood Watch</a></li></ul>`;
      });
    }
    function profile(name) {
      const f = byName[name]; if (!f) return; const p = f.properties;
      if (sel) map.removeLayer(sel);
      sel = L.geoJSON(f, {style: {color: '#13263a', weight: 3, fill: false}, interactive: false}).addTo(map);
      map.fitBounds(sel.getBounds(), {padding: [24, 24]});
      $('muniSel').value = name;
      const bl = {}; Object.values(R.runs).forEach(r => { if (r.by_muni && r.by_muni[name]) bl[r.plan] = (bl[r.plan] || 0) + r.by_muni[name]; });
      const inM = x => x.in_muni === name || (x.muni || '').split(/[\\/,]/).map(s => s.trim()).includes(name);
      const pj = pr.items.filter(inM), docs = [...stud.items.filter(inM)];
      const libDocs = lib.items.filter(x => (x.title + ' ' + x.summary).includes(name) && !docs.some(d => d.url === x.url));
      const marks = HWM.filter(h => { let ok = false; [f].forEach(g => ok = inPoly([h[2], h[1]], g.geometry)); return ok; });
      const yrs = p.by_year || {}, ylist = Object.keys(yrs);
      $('plBody').innerHTML = `<div class="prof"><button class="btn ghost sm printbtn" onclick="window.print()">Print</button><h2>${esc(name)}</h2><p class="sub2">${esc(p.type)} · Chester County</p>` +
        `<div class="kp"><div><b>${p.claims}</b><span>flood-insurance claims since 1978</span></div><div><b>${money(p.paid) || '$0'}</b><span>paid on those claims</span></div><div><b>${p.rl}</b><span>properties flooded more than once${p.rl ? `, ${p.rl_mitigated} mitigated` : ''}</span></div></div>` +
        (p.ida_claims ? `<p>Ida in 2021 brought <b>${p.ida_claims}</b> claims here, ${money(p.ida_paid)} paid.</p>` : '') +
        (ylist.length ? `<h3>Flood-insurance claims by year</h3><div class="chartbox"><canvas id="plChart" aria-label="Claims by year"></canvas></div>` : '<p class="muted">No flood-insurance claims on record for this municipality.</p>') +
        `<h3>Buildings touched by modeled flooding</h3>` + (Object.keys(bl).length ? `<table><tr><th>Storm</th><th class="n">Buildings</th></tr>` +
          [['p03', '10-year storm (6-hour)'], ['p17', '100-year storm'], ['p19w', 'Ida 2021, best match']].filter(([k]) => bl[k] != null).map(([k, n]) => `<tr><td>${n}</td><td class="n">${fmt(bl[k])}</td></tr>`).join('') +
          `</table><p class="fine">Building footprints with at least 0.5 ft of modeled water alongside; not a count of flooded floors. Some storms are not yet run for every model.</p>` : '<p class="muted">Not yet covered by the open models, which so far span the Brandywine above Chadds Ford.</p>') +
        (DMG && DMG.muni[name] ? `<h3>Modeled building damage (screening)</h3><table><tr><th>Storm</th><th class="n">Water above first floor</th><th class="n">Structure damage</th></tr>` + [['ida', 'Ida 2021'], ['y100', '100-year storm'], ['y10', '10-year storm (6-hour)']].filter(([k]) => DMG.muni[name][k]).map(([k, n]) => `<tr><td>${n}</td><td class="n">${fmt(DMG.muni[name][k].above)} buildings</td><td class="n">${money(DMG.muni[name][k].dmg)}</td></tr>`).join('') + `</table><p class="fine">USACE National Structure Inventory buildings and standard depth-damage curves; replacement value, structure only. An order-of-magnitude estimate, not an appraisal. <a href="#checks">Method</a></p>` : '') +
        (marks.length ? `<h3>Ida high-water marks</h3><ul class="plain">${marks.map(h => `<li>${h[0]}: mark ${h[3]} ft, model ${h[7]} ft (${(h[7] - h[3]).toFixed(1)})</li>`).join('')}</ul>` : '') +
        `<h3>Projects</h3>` + (pj.length ? `<ul class="plain">${pj.map(x => `<li><span class="chip" style="background:${PSTAT[x.status]}">${x.status}</span><a href="#projects" data-pid="${x.id}">${esc(x.name)}</a>${x.cost ? ' · ' + money(x.cost) : ''}</li>`).join('')}</ul>` : '<p class="muted">None on record yet.</p>') +
        `<h3>Studies, plans and grants</h3>` + ((docs.length || libDocs.length) ? `<ul class="plain">${[...docs, ...libDocs].map(x => `<li><a href="${x.url}" target="_blank" rel="noopener">${esc(x.title)}</a> <span class="fine">${esc(x.type)}${x.date ? ', ' + esc(x.date) : ''}</span></li>`).join('')}</ul>` : '<p class="muted">None on record yet. County-wide documents are in the <a href="#library">Library</a>.</p>') +
        `<p class="fine" style="margin-top:18px">Sources: FEMA OpenFEMA (claims, insured losses only), the open Brandywine models, Flood Study and municipal records. Screening information, not engineering work.</p></div>`;
      $('plBody').querySelectorAll('a[data-pid]').forEach(a => a.onclick = () => { sessionStorage.setItem('openProject', a.dataset.pid); });
      if (ylist.length) { const all = []; for (let y = 1978; y <= 2026; y++) all.push(y);
        new Chart($('plChart'), {type: 'bar', data: {labels: all, datasets: [{data: all.map(y => yrs[y] || 0), backgroundColor: all.map(y => y === 2021 ? '#a3361f' : '#b9c2ca'), borderWidth: 0}]},
          options: {animation: false, maintainAspectRatio: false, plugins: {legend: {display: false}, tooltip: {callbacks: {label: c => `${c.parsed.y} claims`}}}, scales: {x: {grid: {display: false}, ticks: {maxTicksLimit: 9, font: {size: textPx(11)}}}, y: {beginAtZero: true, ticks: {precision: 0, font: {size: textPx(11)}}, grid: {color: '#eef1f4'}}}}}); }
    }
    window._openPlace = n => { if (byName[n]) profile(n); };
    window._checkPoint = (a, b, lab) => { if (isFinite(a) && isFinite(b)) { document.querySelector('input[name=plTheme][value=flood]').checked = true; theme(); map.setView([a, b], 15); checkPoint(a, b, lab); window.scrollTo(0, 0); } };
    window._runGeo = () => { const q = sessionStorage.getItem('geoQ'); if (!q) return; sessionStorage.removeItem('geoQ'); $('geoQ').value = q; $('geoF').requestSubmit(); };
    const m = location.hash.match(/^#places?\/(.+)$/);
    if (m && m[1].startsWith('@')) { const [a, b] = m[1].slice(1).split(',').map(Number); window._checkPoint(a, b, null); }
    else if (m) profile(decodeURIComponent(m[1]));
    window._runGeo();
  });
}
function inPoly(pt, geom) {
  const rings = geom.type === 'Polygon' ? [geom.coordinates] : geom.coordinates; const [x, y] = pt; let inside = false;
  rings.forEach(poly => { const r = poly[0]; for (let i = 0, j = r.length - 1; i < r.length; j = i++) { const [xi, yi] = r[i], [xj, yj] = r[j];
    if (((yi > y) !== (yj > y)) && (x < (xj - xi) * (y - yi) / (yj - yi) + xi)) inside = !inside; } });
  return inside;
}

// =================================================================== county program
function initProgram() {
  const PHASES = [
    {phase: 0, label: 'Modeled', color: '#2f6b4f', hideInList: true},
    {phase: 1, label: 'Brandywine (built, calibrating)', color: '#79a98f'},
    {phase: 2, label: 'Next: Schuylkill towns', color: '#c9a44c'},
    {phase: 3, label: 'Later: Christina, eastern creeks, Schuylkill tributaries', color: '#b9c2ca'},
    {phase: 4, label: 'Later: rural south-west', color: '#dde2e6'}];
  const css = v => getComputedStyle(document.documentElement).getPropertyValue(v.replace(/var\((.*)\)/, '$1')).trim() || v;
  const colorFor = m => PHASES.find(p => p.phase === m.phase)?.color || '#dde2e6';
  const STYPE = {Study: '#1d5c73', RFP: '#7a5a1d', Plan: '#4f5d6b', Grant: '#6b4f8a'};
  const map = window._mapP = L.map('mapP').setView([39.98, -75.75], 10);
  const light = L.layerGroup(base()).addTo(map);
  const imagery = L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}', {attribution: 'Esri World Imagery', maxZoom: 19});
  Promise.all(['program.json', 'models.geojson', 'watersheds.geojson', 'county_outline.geojson', 'usgs_gauges.geojson', 'noaa_gauges.geojson', 'flow_links.geojson', 'studies.json'].map(f => get('data/' + f)))
  .then(([prog, models, sheds, county, usgs, noaa, links, studies]) => {
    const P = prog.models;
    models.features.forEach(f => Object.assign(f.properties, P[f.properties.model_id] || {}));
    const total = models.features.reduce((s, f) => s + f.properties.sq_mi, 0);
    const doneSq = models.features.filter(f => f.properties.phase === 0).reduce((s, f) => s + f.properties.sq_mi, 0);
        const builtSq = models.features.filter(f => f.properties.phase <= 1).reduce((s, f) => s + f.properties.sq_mi, 0);
    $('barDone').style.width = (builtSq / total * 100).toFixed(1) + '%';
    $('barText').textContent = `${builtSq.toFixed(0)} of ${total.toFixed(0)} sq mi built (${(builtSq / total * 100).toFixed(0)}%): Valley Creek is calibrated; the five other Brandywine models are built and being calibrated.`;
    const byId = {}; models.features.forEach(f => byId[f.properties.model_id] = f.properties);
    const shedLayer = L.geoJSON(sheds, {style: f => ({color: '#fff', weight: 1, fillColor: colorFor(byId[f.properties.model_id]), fillOpacity: .55}),
      onEachFeature: (f, l) => l.bindTooltip(`${f.properties.watershed} (${f.properties.sq_mi} sq mi)<br><b>${byId[f.properties.model_id].model}</b>`, {sticky: true})}).addTo(map);
    const modelLayers = {};
    const modelLayer = L.geoJSON(models, {style: {color: '#1f2937', weight: 2.2, fill: true, fillOpacity: 0},
      onEachFeature: (f, l) => { modelLayers[f.properties.model_id] = l; l.on('click', () => select(f.properties.model_id)); }}).addTo(map);
    const flowLayer = L.layerGroup().addTo(map);
    links.features.forEach(f => { const ll = f.geometry.coordinates.map(([x, y]) => [y, x]);
      L.polyline(ll, {color: '#111', weight: 2.5, dashArray: '6 4', interactive: false}).addTo(flowLayer);
      const [a, b] = ll, ang = Math.atan2(b[0] - a[0], b[1] - a[1]) * 180 / Math.PI;
      L.marker(b, {interactive: false, icon: L.divIcon({className: '', iconSize: [18, 18], iconAnchor: [9, 9], html: `<div style="transform:rotate(${-ang}deg);font-size:18px;line-height:18px;color:#111">&#10148;</div>`})}).addTo(flowLayer); });
    const countyLayer = L.geoJSON(county, {style: {color: '#111', weight: 3.5, fill: false}, interactive: false}).addTo(map);
    map.fitBounds(countyLayer.getBounds(), {padding: [10, 10]});
    map.createPane('gauges'); map.getPane('gauges').style.zIndex = 650;
    const usgsLayer = L.layerGroup().addTo(map), noaaLayer = L.layerGroup().addTo(map);
    usgs.features.forEach(f => { const p = f.properties, [x, y] = f.geometry.coordinates;
      const m = L.circleMarker([y, x], {pane: 'gauges', radius: 5, color: '#fff', weight: 1.5, fillColor: '#1d4ed8', fillOpacity: 1}).addTo(usgsLayer);
      m.bindPopup(`<b>USGS ${p.usgs_id}</b><br>${p.name}<div id="u${p.usgs_id}" class="fine">Loading latest reading…</div><a href="${p.usgs_page}" target="_blank" rel="noopener">USGS page</a>`);
      m.on('popupopen', () => latestUSGS(p.usgs_id)); });
    noaa.features.forEach(f => { const p = f.properties, [x, y] = f.geometry.coordinates;
      const m = L.circleMarker([y, x], {pane: 'gauges', radius: p.forecast_point === 'Yes' ? 8 : 6, color: '#fff', weight: 2, fillColor: p.forecast_point === 'Yes' ? '#e11d48' : '#fda4af', fillOpacity: 1}).addTo(noaaLayer);
      m.bindPopup(`<b>NOAA ${p.lid}</b><br>${p.name}<div id="n${p.lid}" class="fine">Loading status…</div><a href="${p.noaa_page}" target="_blank" rel="noopener">NOAA hydrograph</a>`);
      m.on('popupopen', () => statusNOAA(p.lid)); });
    const studyLayer = L.layerGroup().addTo(map), studyMarkers = {};
    const studyHtml = it => `<span class="chip" style="background:${STYPE[it.type]}">${it.type}</span><b>${esc(it.title)}</b>` +
      `<div class="fine">${esc(it.org)} · ${esc(it.date)}<br><i>${esc(it.status)}</i></div><p style="margin:6px 0">${esc(it.summary)}</p>` +
      `<p style="margin:6px 0"><b>For the models:</b> ${esc(it.for_us)}</p>` +
      `<div class="fine">Models: ${it.models.map(m => byId[m] ? byId[m].model : m).join(', ')}</div><a href="${it.url}" target="_blank" rel="noopener">Open source document ↗</a>`;
    studies.items.forEach(it => { if (it.lat == null) return;
      const m = L.marker([it.lat, it.lon], {pane: 'gauges', icon: L.divIcon({className: '', iconSize: [16, 16], iconAnchor: [8, 8],
        html: `<div style="width:13px;height:13px;transform:rotate(45deg);background:${STYPE[it.type]};border:2px solid #fff;box-shadow:0 0 0 1px #555"></div>`})}).addTo(studyLayer);
      m.bindPopup(studyHtml(it), {maxWidth: popW()}); studyMarkers[it.id] = m; });
    let sFilter = 'All';
    const openStudy = sid => { const it = studies.items.find(x => x.id === sid), mk = studyMarkers[sid];
      if (isPhone()) window.scrollTo({top: 0, behavior: 'smooth'});
      if (mk) { map.setView(mk.getLatLng(), Math.max(map.getZoom(), 12)); mk.openPopup(); }
      else L.popup({maxWidth: popW()}).setLatLng(map.getCenter()).setContent(studyHtml(it)).openOn(map); };
    const renderStudies = () => { const box = $('studies');
      box.innerHTML = studies.items.filter(it => sFilter === 'All' || it.type === sFilter).map(it =>
        `<div class="study" data-sid="${it.id}"><span class="chip" style="background:${STYPE[it.type]}">${it.type}</span><b>${esc(it.title)}</b><div class="fine">${esc(it.date)} · ${esc(it.status)}</div></div>`).join('');
      box.querySelectorAll('.study').forEach(el => el.onclick = () => openStudy(el.dataset.sid)); };
    $('sfilters').innerHTML = ['All', ...Object.keys(STYPE)].map(t => `<button data-t="${t}" class="${t === 'All' ? 'on' : ''}">${t}</button>`).join('');
    document.querySelectorAll('#sfilters button').forEach(b => b.onclick = () => { sFilter = b.dataset.t; document.querySelectorAll('#sfilters button').forEach(x => x.classList.toggle('on', x === b)); renderStudies(); });
    renderStudies();
    const lc = L.control.layers({'Light map': light, 'Imagery': imagery}, {'Watersheds by status': shedLayer, 'Model outlines': modelLayer, 'Flow between models': flowLayer, 'County line': countyLayer, 'USGS gauges': usgsLayer, 'NOAA river gauges': noaaLayer, 'Studies, plans & RFPs': studyLayer}, {collapsed: true}).addTo(map);
    nfip.then(fc => lc.addOverlay(nfipLayer(fc), 'Flood-insurance claims by municipality (FEMA)'));
    projects.then(pr => lc.addOverlay(L.layerGroup(pr.items.filter(p => p.lat != null).map(p => L.marker([p.lat, p.lon], {pane: 'gauges', icon: projIcon(p)}).bindPopup(projHtml(p), {maxWidth: popW()}))), 'Flood projects (see Projects page)'));
    const legend = L.control({position: 'bottomright'});
    legend.onAdd = () => { const d = L.DomUtil.create('div', 'legend');
      d.innerHTML = `<div style="cursor:pointer;font-weight:600" onclick="this.nextElementSibling.style.display=this.nextElementSibling.style.display==='none'?'':'none'">Legend ▾</div><div style="${isPhone() ? 'display:none' : ''}">` +
        PHASES.map(p => `<div><span class="sw" style="background:${css(p.color)}"></span>${p.label}</div>`).join('') +
        
        `<div>&#10148; feeds the next model</div>` + Object.entries(STYPE).map(([k, c]) => `<div><span class="sw" style="background:${c};transform:rotate(45deg)"></span>${k}</div>`).join('') + `</div>`;
      return d; };
    legend.addTo(map);
    const list = $('pList');
    PHASES.filter(ph => !ph.hideInList).forEach(ph => {
      const ms = models.features.map(f => f.properties).filter(p => p.phase === ph.phase || (ph.phase === 1 && p.phase === 0)).sort((a, b) => a.build_order - b.build_order);
      if (!ms.length) return;
      list.insertAdjacentHTML('beforeend', `<h4>${ph.label} · ${ms.reduce((s, p) => s + p.sq_mi, 0).toFixed(0)} sq mi</h4>`);
      ms.forEach(p => list.insertAdjacentHTML('beforeend', `<div class="model" data-id="${p.model_id}"><span class="sw" style="background:${colorFor(p)}"></span><div>` +
        `<div class="n">${p.model}<span class="tag">${p.sq_mi} sq mi</span>${p.status !== 'Planned' ? `<span class="tag" style="background:${colorFor(p)};color:${p.phase > 1 ? '#13263a' : '#fff'}">${p.status}</span>` : ''}</div><div class="m">${p.towns}</div></div></div>`));
    });
    list.querySelectorAll('.model').forEach(el => el.onclick = () => select(el.dataset.id));
    function select(id) {
      const p = byId[id], l = modelLayers[id];
      Object.values(modelLayers).forEach(x => x.setStyle({weight: 2.2, color: '#1f2937'}));
      l.setStyle({weight: 5, color: '#111'}); l.bringToFront(); map.fitBounds(l.getBounds(), {padding: [30, 30]});
      document.querySelectorAll('.model').forEach(e => e.classList.toggle('sel', e.dataset.id === id));
      const rel = studies.items.filter(it => it.models.includes(id) && it.models.length < 10);
      const d = $('pDetail'); d.style.display = 'block';
      d.innerHTML = `<h3>${p.model}</h3><div class="fine">${p.status} · ${p.phase === 0 ? 'done' : 'phase ' + p.phase}</div><p style="margin:6px 0">${p.notes}</p>` +
        `<table class="fine"><tr><td>Area</td><td><b>${p.sq_mi} sq mi</b></td></tr><tr><td>Inflow from</td><td>${p.inflow_from}</td></tr><tr><td>Drains to</td><td>${p.drains_to}</td></tr><tr><td>Towns</td><td>${p.towns}</td></tr><tr><td>Gauges</td><td>${p.usgs_gauges} USGS, ${p.noaa_forecast_points} NOAA forecast</td></tr></table>` +
        (['M01', 'M02', 'M03', 'M04', 'M05', 'M12'].includes(id) ? `<p style="margin:6px 0"><a href="#brandywine">See Brandywine results →</a></p>` : '') +
        (p.dashboard ? `<p style="margin:6px 0"><a href="${p.dashboard}" target="_blank" rel="noopener">${esc(p.dashboard_label || 'Open the flood dashboard')} ↗</a></p>` : '') +
        (rel.length ? `<div class="fine" style="margin-top:6px"><b>Related studies, plans &amp; RFPs</b></div>` + rel.map(it => `<div class="fine" style="margin:3px 0"><span class="chip" style="background:${STYPE[it.type]}">${it.type}</span><a href="#program" data-s="${it.id}">${esc(it.title)}</a></div>`).join('') : '');
      d.querySelectorAll('a[data-s]').forEach(a => a.onclick = e => { e.preventDefault(); openStudy(a.dataset.s); });
      if (isPhone()) window.scrollTo({top: 0, behavior: 'smooth'});
    }
  });
}
function latestUSGS(id) {
  const el = () => $('u' + id);
  fetch(`https://api.waterdata.usgs.gov/ogcapi/v0/collections/latest-continuous/items?f=json&monitoring_location_id=USGS-${id}&limit=20`).then(r => r.json()).then(j => {
    const v = {}; j.features.forEach(f => v[f.properties.parameter_code] = f.properties); const s = v['00065'], q = v['00060'];
    if (el()) el().innerHTML = (s ? `Stage <b>${s.value} ft</b>` : '') + (q ? ` · Flow <b>${q.value} cfs</b>` : '') + ((s || q) ? `<br>${new Date((s || q).time).toLocaleString()}` : 'No recent reading');
  }).catch(() => { if (el()) el().textContent = 'Could not reach USGS'; });
}
function statusNOAA(lid) {
  const el = () => $('n' + lid);
  fetch(`https://api.water.noaa.gov/nwps/v1/gauges/${lid}`).then(r => r.json()).then(g => {
    const o = g.status?.observed, f = g.status?.forecast;
    const f2 = x => x && x.primary > -999 ? `${x.primary} ${x.primaryUnit} (${x.floodCategory === 'no_flooding' ? 'no flooding' : x.floodCategory})` : 'none';
    if (el()) el().innerHTML = `Now: <b>${f2(o)}</b><br>Forecast crest: <b>${f2(f)}</b>`;
  }).catch(() => { if (el()) el().textContent = 'Could not reach NOAA'; });
}

// =================================================================== Brandywine
let chart = null;
function bTab(t) {
  document.querySelectorAll('#btabs button').forEach(x => x.classList.toggle('on', x.dataset.t === t));
  document.querySelectorAll('#p-brandywine .pp').forEach(p => p.classList.toggle('on', p.id === 'b-' + t));
  if (t === 'run') drawRun();
}
function initBrandywine() {
  document.querySelectorAll('#btabs button').forEach(b => b.onclick = () => bTab(b.dataset.t));
  $('lbtn').onclick = () => { const o = $('ctlB').classList.toggle('open'); $('lbtn').setAttribute('aria-expanded', o); };
  const map = window._mapB = L.map('mapB').setView([39.99, -75.74], 11);
  base().forEach(l => l.addTo(map));
  const icon = (c, round) => L.divIcon({className: '', html: `<div class="mk" style="background:${c};${round ? 'border-radius:50%' : ''}"></div>`, iconSize: [14, 14]});
  const projL = L.layerGroup(PROJ.map(p => L.marker([p[5], p[6]], {icon: icon(p[3] === 'High' ? '#8a5a12' : p[3] === 'Medium' ? '#b7862b' : '#d9b46a')}).bindPopup(`<b>${p[1]}</b><br>${p[0]} · ${p[2]}<br>Flood Study priority: ${p[3]}<br>Model: ${MODELNAME[p[4]]}${p[7] ? '<br><i>Location approximate</i>' : ''}`)));
  const damL = L.layerGroup(DAMS.map(d => L.marker([d[5], d[6]], {icon: icon('#4f5d6b')}).bindPopup(`<b>${d[0]} Dam</b><br>${d[1]} · ${d[2]}<br>${d[4]}`)));
  const gaugeL = L.layerGroup(GAUGES.map(g => L.marker([g[2], g[3]], {icon: icon('#13263a', 1)}).bindPopup(`<b>${usgsLink(g[0])}</b><br>${g[1]}<br>Gauge record: 10-yr ~${fmt(g[5])} cfs, 100-yr ~${fmt(g[6])} cfs${g[7] ? `<br>Ida 2021 peak: ${fmt(g[7])} cfs` : ''}${g[4] ? `<br>Flood Study: ${g[4]}` : ''}`)));
  const hwmL = hwmLayer();
  const maryL = L.layerGroup(), bl = L.layerGroup(); let ov = [];
  get('results/mary_footprint.geojson').then(g => maryL.addLayer(L.geoJSON(g, {style: {color: '#4b3f8f', weight: 2, fillColor: '#7a68b8', fillOpacity: .35, dashArray: '4 3'}}).bindPopup('<b>Mary Street floodplain cut (tested)</b><br>About 42 acres lowered 1.5 ft on average. 100-year result: about 1 ft lower near the site, no measurable change downstream.')));
  const usgsL = L.layerGroup();
  get('data/usgs_ida_extent.geojson').then(g => usgsL.addLayer(L.geoJSON(g, {style: {color: '#a3361f', weight: 2, dashArray: '5 4', fill: false}}).bindPopup(f => `<b>USGS mapped Ida flooding, ${f.feature.properties.name}</b><br>Drawn by USGS from surveyed high-water marks. Compare with the modeled Ida depths underneath.`)));
  const tog = {lProj: projL, lDam: damL, lGauge: gaugeL, lHwm: hwmL, lUsgs: usgsL, lMary: maryL, lBld: bl};
  Object.entries(tog).forEach(([id, l]) => { if ($(id).checked) l.addTo(map); $(id).onchange = e => e.target.checked ? l.addTo(map) : map.removeLayer(l); });
  $('lDepth').onchange = () => draw();
  $('storm').innerHTML = STORMS.map(s => `<option value="${s.id}">${s.name}</option>`).join('');
  $('storm').onchange = () => { draw(); drawRun(); };
  window._zoomB = (a, b, z) => { map.setView([a, b], z || 15); if (isPhone()) window.scrollTo({top: 0, behavior: 'smooth'}); };
  const runs = p => Object.values(R.runs).filter(r => r.plan === p).sort((a, b) => MODELORDER.indexOf(a.model) - MODELORDER.indexOf(b.model));
  const r = (m, p) => R.runs[m + '_' + p];
  function draw() {
    ov.forEach(o => map.removeLayer(o)); ov = []; bl.clearLayers();
    const p = $('storm').value, rs = runs(p);
    $('cov').textContent = 'Covers: ' + (rs.map(x => MODELNAME[x.model]).join(', ') || 'none yet');
    if ($('lDepth').checked) depthLayers(p, rs, .85).forEach(l => ov.push(l.addTo(map)));
    rs.forEach(x => {
      x.bpts.forEach(([a, b, d]) => L.circleMarker([a, b], {radius: d >= 2 ? 3 : 2, color: '#dc2626', weight: 0, fillOpacity: .75}).bindTooltip(`Building · ${d} ft`).addTo(bl)); });
    const dt = rs.reduce((s, x) => s + (x.by_muni.Downingtown || 0), 0), b = rs.reduce((s, x) => s + x.bldg, 0), a = rs.reduce((s, x) => s + x.acres, 0);
    $('bKpis').innerHTML = `<div><b>${fmt(a)}</b><span>acres under ¼ ft+</span></div><div><b>${fmt(b)}</b><span>buildings touched</span></div><div><b>${rs.some(x => x.model === 'M02') ? fmt(dt) : '–'}</b><span>in Downingtown</span></div>`;
    $('bKpiNote').textContent = `${$('storm').selectedOptions[0].text} · ${rs.length} of 6 models`;
    $('tModels').innerHTML = '<tr><th>Model</th><th class="n">Acres</th><th class="n">Buildings</th><th class="n">Outlet peak (cfs)</th></tr>' +
      MODELORDER.map(m => { const x = r(m, p), o = R.runs[m + '_p03'] || R.runs[m + '_p17'];
        return `<tr class="click" data-m="${m}"><td>${MODELNAME[m]}</td><td class="n">${x ? fmt(x.acres) : '<span class="fine">not run</span>'}</td><td class="n">${x ? fmt(x.bldg) : ''}</td><td class="n">${x && x.peak && x.peak.Outlet ? fmt(x.peak.Outlet) : ''}</td></tr>`; }).join('');
    document.querySelectorAll('#tModels tr[data-m]').forEach(tr => tr.onclick = () => { const x = r(tr.dataset.m, p) || R.runs[tr.dataset.m + '_p03']; if (x) { map.fitBounds(x.bounds); if (isPhone()) window.scrollTo({top: 0, behavior: 'smooth'}); } });
  }
  results.then(() => { draw(); tables(); drawRun(); });
  function tables() {
    const RFP = [
     ['Existing flooding, 10-yr storm', st('ok', 'done'), 'Depth map, buildings, flows; 24-hour storm run upstream'],
     ['Existing flooding, 100-yr storm', st('ok', 'done'), 'Done for Downingtown and upstream; within 6% of the gauge record at Dowlin Forge, 17% high below Downingtown'],
     ['25 and 50-yr storms', st('pend', 'queued'), 'Plans built'],
     ['Ida 2021', st('warn', 'calibrating'), 'Radar rain on wet ground: within 1 ft at 8 of 12 USGS marks; 1.4–1.8 ft low downtown'],
     ['Ten capital projects, before and after', st('ok', 'started'), 'Mary Street floodplain cut tested (100-yr); others can be drawn into the terrain'],
     ['Downstream effects of each project', st('ok', 'built in'), 'East Branch from Marsh Creek to the confluence in one model'],
     ['Concepts, costs, ranking', '—', 'GEI; the models supply the benefits (depth removed, buildings out of the water)'],
     ['Real-time 2D mapping (optional task, not purchased)', st('ok', 'prototype'), '<a href="../Brandywine/" target="_blank" rel="noopener">Brandywine Flood Watch ↗</a>']];
    $('tRfp').innerHTML = '<tr><th>RFP item</th><th>Status</th><th>What the models give</th></tr>' + RFP.map(x => `<tr><td>${x[0]}</td><td>${x[1]}</td><td>${x[2]}</td></tr>`).join('');
    const keep = Object.entries(R.downingtown).filter(([k]) => !/S Lloyd|Beaver Creek at Lancaster/.test(k));
    const w = (v, k) => v[k] ? v[k].wse.toFixed(1) : '–';
    $('tDt').innerHTML = '<tr><th>Location</th><th class="n">10-yr</th><th class="n">100-yr</th><th class="n">Ida</th></tr>' +
      keep.map(([k, v]) => `<tr class="click" onclick="_zoomB(${v.lat},${v.lon},16)"><td>${k}</td><td class="n">${w(v, 'p03')}</td><td class="n">${w(v, 'p17')}</td><td class="n">${w(v, 'p19w')}</td></tr>`).join('');
    $('tBld').innerHTML = '<tr><th>Storm</th><th class="n">Downingtown</th><th class="n">Caln</th><th class="n">East Brandywine</th></tr>' +
      [['10-yr storm (6-hour)', 'p03'], ['100-yr storm', 'p17'], ['Ida 2021, best match', 'p19w']].map(([n, p]) => { const x = r('M02', p); return x ? `<tr><td>${n}</td><td class="n">${x.by_muni.Downingtown || 0}</td><td class="n">${x.by_muni.Caln || 0}</td><td class="n">${x.by_muni['East Brandywine'] || 0}</td></tr>` : ''; }).join('');
    $('tProj').innerHTML = '<tr><th>Project</th><th>Where</th><th>Priority</th><th>Model</th></tr>' + PROJ.map(p => `<tr class="click" onclick="_zoomB(${p[5]},${p[6]},16)"><td>${p[1]}</td><td>${p[2]}</td><td>${p[3]}</td><td>${MODELNAME[p[4]]}</td></tr>`).join('');
    $('tGage').innerHTML = '<tr><th>Gauge</th><th>Study recommendation</th></tr>' + GAUGES.filter(g => g[4]).map(g => `<tr class="click" onclick="_zoomB(${g[2]},${g[3]},14)"><td>${g[1]}<br><span class="fine">${usgsLink(g[0])}</span></td><td>${g[4]}</td></tr>`).join('') +
      '<tr><td>Beaver Creek at Mary Street, Downingtown</td><td>Develop a new NWS flood stage</td></tr><tr><td>Buck Run at Doe Run<br><span class="fine">' + usgsLink('01480629') + '</span></td><td>Develop a new NWS flood stage</td></tr>';
    const dg = (d, p) => { const x = r(d[3], p); if (!x) return '–'; const k = Object.keys(x.dams).find(k => k.toLowerCase().startsWith(d[0].split(' ')[0].toLowerCase())); return k ? `${x.dams[k].pool_max} / ${fmt(x.dams[k].q_out)}` : '–'; };
    $('tDam').innerHTML = '<tr><th>Dam</th><th class="n">10-yr 24h</th><th class="n">100-yr 24h</th><th class="n">Ida</th><th>Flood Study</th></tr>' +
      DAMS.map(d => `<tr class="click" onclick="_zoomB(${d[5]},${d[6]},15)"><td>${d[0]}</td><td class="n">${dg(d, 'p14')}</td><td class="n">${dg(d, 'p17')}</td><td class="n">${dg(d, 'p19w')}</td><td class="fine">${d[4]}</td></tr>`).join('');
    $('runSel').innerHTML = MODELORDER.filter(m => m !== 'M01').map(m => `<option value="${m}">${MODELNAME[m]}</option>`).join('');
    $('runSel').onchange = drawRun;
  }
}
function drawRun() {
  if (!R || !$('runSel').value || !$('b-run').classList.contains('on')) return;
  const m = $('runSel').value, p = $('storm').value, x = R.runs[m + '_' + p];
  if (chart) { chart.destroy(); chart = null; }
  if (!x || !x.t || !x.t.length) { $('tRun').innerHTML = `<tr><td>${MODELNAME[m]} has not been run for this storm yet.</td></tr>`; return; }
  const ds = Object.entries(x.hyd).map(([k, v]) => ({label: k.replace('_', ' '), data: v, borderColor: k === 'Outlet' ? '#0f5f8c' : '#94a3b8', borderWidth: k === 'Outlet' ? 2.4 : 1.4, pointRadius: 0, tension: .2}));
  Object.entries(x.dams).forEach(([k, d]) => ds.push({label: k.replace(/Dam$/, '').replace(/([a-z])([A-Z])/g, '$1 $2') + ' Dam outflow', data: d.q_t, borderColor: '#16a34a', borderDash: [4, 3], borderWidth: 1.3, pointRadius: 0}));
  chart = new Chart($('hyd'), {type: 'line', data: {labels: x.t.map(v => v.toFixed(1)), datasets: ds},
    options: {animation: false, maintainAspectRatio: false, interaction: {mode: 'index', intersect: false},
      plugins: {legend: {labels: {boxWidth: 10, font: {size: textPx(10)}}}, tooltip: {callbacks: {label: c => `${c.dataset.label}: ${fmt(c.parsed.y)} cfs`}}},
      scales: {x: {title: {display: true, text: 'hours', font: {size: textPx(10)}}, ticks: {maxTicksLimit: 8, font: {size: textPx(10)}}}, y: {title: {display: true, text: 'cfs', font: {size: textPx(10)}}, ticks: {font: {size: textPx(10)}}}}}});
  $('tRun').innerHTML = `<tr><th>Boundary</th><th class="n">Peak (cfs)</th></tr>` + Object.entries(x.peak).map(([k, v]) => `<tr><td>${k.replace('_', ' ')}</td><td class="n">${fmt(v)}</td></tr>`).join('') +
    `<tr><td class="fine" colspan="2">Run time ${x.runtime} · volume error ${x.vol_err.toFixed(3)}%</td></tr>`;
}

// =================================================================== checks
function initChecks() {
  get('data/damage.json').then(D => { if (!$('cDmg')) return;
    $('cDmg').innerHTML = '<tr><th>Storm</th><th class="n">Buildings in modeled flooding</th><th class="n">Water above first floor</th><th class="n">Structure damage</th></tr>' + ['ida', 'y100', 'y10'].map(k => { const x = D.scen[k]; return `<tr><td>${esc(x.name)}</td><td class="n">${fmt(x.bldg)}</td><td class="n">${fmt(x.above)}</td><td class="n">${money(x.dmg)}</td></tr>`; }).join('');
    const top = Object.entries(D.muni).filter(([, v]) => v.ida).sort((a, b) => b[1].ida.dmg - a[1].ida.dmg).slice(0, 4).map(([m, v]) => `${m} ${money(v.ida.dmg)}`).join(', ');
    $('cDmgNote').textContent = 'Ida damage by municipality (modeled area): ' + top + '. The main stem below the forks is not in the Ida or 100-year totals yet; they will grow when those runs finish.'; });
  results.then(() => {
    const r = (m, p) => R.runs[m + '_' + p], q = (m, p) => r(m, p) && r(m, p).peak ? r(m, p).peak.Outlet : null;
    const F = [
      ['East Branch at Dowlin Forge (60 sq mi, ' + usgsLink('01480700') + ')', 5505, 11591, 'FEMA 100-yr 6,549', q('M03', 'p14'), q('M03', 'p17')],
      ['East Branch below Downingtown (90 sq mi, ' + usgsLink('01480870') + ')', 7578, 14861, 'At the confluence (123 sq mi): 10-yr 8,417 / 100-yr 12,605', 7050, 17400],
      ['West Branch at Coatesville (' + usgsLink('01480500') + ')', 5145, 11510, '', 5180, 13750],
      ['West Branch at Modena (' + usgsLink('01480617') + ')', 6481, 13720, '', 6200, 16550],
      ['Brandywine at Chadds Ford (287 sq mi, ' + usgsLink('01481000') + ')', 15434, 31913, '10-yr 17,137 / 100-yr 32,711', null, 51000]];
    $('cFlow').innerHTML = '<tr><th>Location</th><th class="n">Gauge 10-yr</th><th class="n">Gauge 100-yr</th><th>Flood Study</th><th class="n">Model 10-yr</th><th class="n">Model 100-yr</th></tr>' +
      F.map(f => `<tr><td>${f[0]}</td><td class="n">${fmt(f[1])}</td><td class="n">${fmt(f[2])}</td><td class="fine">${f[3]}</td><td class="n">${f[4] ? ([7050, 5180, 6200].includes(f[4]) ? '~' : '') + fmt(f[4]) + '<br>' + pct(f[4], f[1]) : '<span class="fine">not yet run</span>'}</td><td class="n">${f[5] ? ([17400, 13750, 16550, 51000].includes(f[5]) ? '~' : '') + fmt(f[5]) + '<br>' + pct(f[5], f[2]) : '<span class="fine">not yet run</span>'}</td></tr>`).join('');
    $('cRain').innerHTML = '<tr><th>Rain gauge</th><th class="n">Gauge</th><th class="n">Radar</th><th class="n">Diff</th></tr>' + RAIN.map(x => `<tr><td>${x[0]}</td><td class="n">${x[1].toFixed(2)}</td><td class="n">${x[2].toFixed(2)}</td><td class="n">${pct(x[2], x[1])}</td></tr>`).join('');
    $('cHwm').innerHTML = '<tr><th>High-water mark (East Branch)</th><th class="n">Ida mark</th><th class="n">Even rain</th><th class="n">Radar, normal ground</th><th class="n">Radar, wet ground</th><th>USGS mark</th></tr>' +
      HWM.map(h => `<tr><td>${h[0]}</td><td class="n">${h[3].toFixed(1)}</td><td class="n">${h[5].toFixed(1)} <span class="neg">(${(h[5] - h[3]).toFixed(1)})</span></td><td class="n">${h[6].toFixed(1)} <span class="neg">(${(h[6] - h[3]).toFixed(1)})</span></td><td class="n"><b>${h[7].toFixed(1)}</b> <span class="neg">(${(h[7] - h[3]).toFixed(1)})</span></td><td class="fine">${h[4]}</td></tr>`).join('');
    $('cIdaQ').innerHTML = '<tr><th>Ida peak flow (cfs)</th><th class="n">Measured or Study</th><th class="n">Normal ground</th><th class="n">Diff</th><th class="n">Wet ground</th><th class="n">Diff</th></tr>' +
      `<tr><td>East Branch at Dowlin Forge (${usgsLink('01480700')})</td><td class="n">16,100 measured</td><td class="n">${fmt(q('M03', 'p19'))}</td><td class="n">${pct(q('M03', 'p19'), 16100)}</td><td class="n"><b>13,984</b></td><td class="n">${pct(13984, 16100)}</td></tr>` +
      `<tr><td>East Branch below Downingtown (${usgsLink('01480870')})</td><td class="n">21,000 measured</td><td class="n">~18,000</td><td class="n">${pct(18000, 21000)}</td><td class="n"><b>~28,000</b></td><td class="n">${pct(28000, 21000)}</td></tr>` +
      `<tr><td>East Branch at the confluence</td><td class="n">25,000 Study estimate</td><td class="n">${fmt(q('M02', 'p19'))}</td><td class="n">${pct(q('M02', 'p19'), 25000)}</td><td class="n"><b>37,332</b></td><td class="n">${pct(37332, 25000)}</td></tr>` +
      `<tr><td>West Branch at Modena (${usgsLink('01480617')})</td><td class="n">12,300 measured</td><td class="n">~11,300</td><td class="n">${pct(11300, 12300)}</td><td class="n"><b>~17,700</b></td><td class="n">${pct(17700, 12300)}</td></tr>` +
      `<tr><td>Brandywine at Chadds Ford (${usgsLink('01481000')})</td><td class="n">49,000 measured</td><td class="n fine">not run</td><td></td><td class="n"><b>~68,000</b></td><td class="n">${pct(68000, 49000)}</td></tr>`;
  });
}
route();
