/* Open West Whiteland — live widgets, filters, charts and maps. No build step. */
'use strict';
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
const LAT = 40.0227, LON = -75.6239; // township centroid
const getJSON = (u, o = {}) => fetch(u, o).then(r => { if (!r.ok) throw new Error(r.status); return r.json(); });

/* ---------- "More" sheet on phones ---------- */
const moreBtn = $('#moreBtn'), sheet = $('#moreSheet');
if (moreBtn) {
  moreBtn.addEventListener('click', () => { const open = sheet.hidden; sheet.hidden = !open; moreBtn.setAttribute('aria-expanded', open); });
  sheet.addEventListener('click', e => { if (e.target === sheet) { sheet.hidden = true; moreBtn.setAttribute('aria-expanded', 'false'); } });
}

/* ---------- Right now (home) ---------- */
const WMO = { 0: 'Clear', 1: 'Mostly clear', 2: 'Partly cloudy', 3: 'Cloudy', 45: 'Fog', 48: 'Freezing fog', 51: 'Light drizzle', 53: 'Drizzle', 55: 'Heavy drizzle',
  61: 'Light rain', 63: 'Rain', 65: 'Heavy rain', 66: 'Freezing rain', 67: 'Freezing rain', 71: 'Light snow', 73: 'Snow', 75: 'Heavy snow', 77: 'Snow grains',
  80: 'Showers', 81: 'Showers', 82: 'Heavy showers', 85: 'Snow showers', 86: 'Snow showers', 95: 'Thunderstorms', 96: 'Thunderstorms with hail', 99: 'Thunderstorms with hail' };
if ($('#now')) {
  const t = $('#nowTime'); const tick = () => { t.textContent = new Date().toLocaleString('en-US', { weekday: 'short', hour: 'numeric', minute: '2-digit', timeZone: 'America/New_York' }); }; tick(); setInterval(tick, 30000);
  getJSON(`https://api.open-meteo.com/v1/forecast?latitude=${LAT}&longitude=${LON}&current=temperature_2m,weather_code,wind_speed_10m,precipitation&daily=temperature_2m_max,temperature_2m_min,precipitation_sum,precipitation_probability_max&temperature_unit=fahrenheit&wind_speed_unit=mph&precipitation_unit=inch&timezone=America%2FNew_York&forecast_days=1`)
    .then(j => {
      const c = j.current, d = j.daily;
      $('#wx').innerHTML = `<span class="t">${Math.round(c.temperature_2m)}°</span><span class="c"><b>${esc(WMO[c.weather_code] || '')}</b><small>High ${Math.round(d.temperature_2m_max[0])}° · Low ${Math.round(d.temperature_2m_min[0])}° · ${d.precipitation_probability_max[0]}% chance of rain · wind ${Math.round(c.wind_speed_10m)} mph</small></span>`;
    }).catch(() => { $('#wx').innerHTML = '<span class="muted">Weather unavailable right now.</span>'; });
  getJSON(`https://api.weather.gov/alerts/active?point=${LAT},${LON}`, { headers: { Accept: 'application/geo+json' } }).then(j => {
    const a = (j.features || []).map(f => f.properties);
    if (!a.length) return;
    const el = $('#alerts'); el.hidden = false;
    el.innerHTML = a.slice(0, 2).map(p => `<a href="https://alerts.weather.gov/search?point=${LAT},${LON}">${esc(p.event)}</a> <span>until ${new Date(p.ends || p.expires).toLocaleString('en-US', { weekday: 'short', hour: 'numeric', minute: '2-digit' })}</span>`).join('<br>');
  }).catch(() => {});
  getJSON('https://waterservices.usgs.gov/nwis/iv/?format=json&sites=01480870&parameterCd=00065&siteStatus=all').then(j => {
    const ts = j.value.timeSeries[0], v = ts.values[0].value.slice(-1)[0];
    $('#river').innerHTML = `${(+v.value).toFixed(1)} ft`;
  }).catch(() => { $('#river').textContent = 'unavailable'; });
}

/* ---------- Live traffic cameras (Windy, via the YugeWeather relay) ---------- */
const PLACES = window.PLACES || null;
function camGrid(el, cams) {
  if (!cams.length) { el.innerHTML = '<p class="muted">No cameras are reporting right now.</p>'; return; }
  el.innerHTML = cams.map(c => `<a class="cam" href="${esc(c.link)}" rel="noopener"><img src="${esc(c.image)}" width="${c.width}" height="${c.height}" alt="Traffic camera view" loading="lazy"><span>${esc(c.label)}<small>Updated ${new Date(c.updated).toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' })}</small></span></a>`).join('');
}
const NEAR = [['Exton station', 40.0194, -75.6217], ['Exton Square Mall', 40.0315, -75.6236], ['Main Street at Exton', 40.0228, -75.628], ['Whitford', 40.0146, -75.6381],
  ['Rt 100 & Rt 113 area', 40.0465, -75.6335], ['Boot Rd', 40.0077, -75.6195], ['Exton Park', 40.0427, -75.6107], ['Rt 202 / Rt 100', 40.0021, -75.6164], ['Clover Mill Rd', 40.0175, -75.6403], ['Rt 30 Bypass', 40.0125, -75.648]];
function nearest(lat, lon) {
  let b = null, bd = 1e9; for (const [n, a, o] of NEAR) { const d = (a - lat) ** 2 + ((o - lon) * .77) ** 2; if (d < bd) { bd = d; b = n; } }
  return Math.sqrt(bd) * 111 < 1.6 ? 'Near ' + b : 'West Whiteland area';
}
let CAMS = null;
const camsReady = getJSON(`https://yugeweather.com/api/webcams?lat=${LAT}&lon=${LON}&radius=7&limit=20`).then(j => {
  CAMS = (j.webcams || []).filter(c => (c.title || '').includes('West Whiteland')).map(c => ({ ...c, label: nearest(c.lat, c.lon) }));
  return CAMS;
}).catch(() => (CAMS = []));
if ($('#camGrid')) camsReady.then(c => camGrid($('#camGrid'), c));

/* ---------- services search ---------- */
const sq = $('#sq');
if (sq) {
  const items = $$('.svc li'), secs = $$('.svc');
  const run = () => {
    const q = sq.value.trim().toLowerCase().split(/\s+/).filter(Boolean); let any = 0;
    items.forEach(li => { const k = li.dataset.k; const ok = q.every(w => k.includes(w)); li.hidden = !ok; any += ok; });
    secs.forEach(s => { s.hidden = !s.querySelector('li:not([hidden])'); });
    $('#svcEmpty').hidden = !!any;
  };
  sq.addEventListener('input', run);
  const p = new URLSearchParams(location.search).get('q'); if (p) { sq.value = p; run(); }
}

/* ---------- meetings filter ---------- */
if ($('#mlist')) {
  let body = '', yr = $('#yr').value;
  const rows = $$('.mrow');
  const run = () => rows.forEach(r => { r.hidden = !((!body || r.dataset.b === body) && (!yr || r.dataset.y === yr)); });
  $$('.chip').forEach(c => c.addEventListener('click', () => { $$('.chip').forEach(x => x.setAttribute('aria-pressed', 'false')); c.setAttribute('aria-pressed', 'true'); body = c.dataset.b; run(); }));
  $('#yr').addEventListener('change', e => { yr = e.target.value; run(); });
  run();
}

/* ---------- budget charts ---------- */
if (window.REV && window.Chart) {
  Chart.defaults.font.family = "'Public Sans', system-ui, sans-serif"; Chart.defaults.color = '#4a5a61';
  const pal = ['#12464c', '#1f6b73', '#3c8f97', '#6db3b8', '#e3a72f', '#efc777', '#5e8a3a', '#a3b9a9', '#c9d3cf', '#8a9a9e'];
  const money = v => '$' + (v >= 1e6 ? (v / 1e6).toFixed(1) + 'M' : Math.round(v / 1e3) + 'K');
  const bar = (id, rows) => new Chart(document.getElementById(id), {
    type: 'bar', data: { labels: rows.map(r => r[0]), datasets: [{ data: rows.map(r => r[1]), backgroundColor: rows.map((_, i) => pal[i % pal.length]), borderRadius: 4 }] },
    options: { indexAxis: 'y', maintainAspectRatio: false, plugins: { legend: { display: false }, tooltip: { callbacks: { label: c => money(c.raw) } } },
      scales: { x: { ticks: { callback: money }, grid: { color: '#e6eae7' } }, y: { ticks: { autoSkip: false, font: { size: 11.5 }, callback(v) { const l = this.getLabelForValue(v); return l.length > 30 ? l.slice(0, 28) + '…' : l; } }, grid: { display: false } } } }
  });
  bar('revChart', window.REV); bar('depChart', window.DEP);
}

/* ---------- maps ---------- */
function esri(s, o = {}) { return L.tileLayer(`https://server.arcgisonline.com/ArcGIS/rest/services/${s}/MapServer/tile/{z}/{y}/{x}`, { maxZoom: 19, maxNativeZoom: 16, attribution: 'Basemap &copy; Esri, HERE, Garmin, &copy; OpenStreetMap contributors', ...o }); }
function baseMap(id, zoom = 13) {
  const map = L.map(id, { scrollWheelZoom: false, zoomControl: true }).setView([LAT, LON], zoom);
  map.on('focus', () => map.scrollWheelZoom.enable());
  const streets = L.layerGroup([esri('Canvas/World_Light_Gray_Base'), esri('Canvas/World_Light_Gray_Reference', { pane: 'shadowPane' })]).addTo(map);
  const sat = L.layerGroup([esri('World_Imagery', { maxNativeZoom: 19 }), esri('Reference/World_Transportation', { pane: 'shadowPane', opacity: .55 })]);
  fetch('data/boundary.geojson').then(r => r.json()).then(g => {
    const b = L.geoJSON(g, { interactive: false, style: { color: '#12464c', weight: 3, dashArray: '1 7', lineCap: 'round', fill: false } }).addTo(map);
    map.fitBounds(b.getBounds(), { padding: [10, 10] });
  });
  return { map, bases: { Streets: streets, Satellite: sat } };
}
const KC = { Residential: '#1f6b73', 'Mixed use': '#b8322b', Commercial: '#e3a72f', Industrial: '#6b4f2a', School: '#5e8a3a', Parks: '#3c8f97', Zoning: '#4a5a61' };
const dot = c => L.divIcon({ className: '', html: `<div class="pin" style="background:${c}"></div>`, iconSize: [14, 14], iconAnchor: [7, 7] });
function pinLayer(pins) {
  return L.layerGroup(pins.filter(p => p.p).map(p => L.marker(p.p, { icon: dot(KC[p.k] || (p.k.startsWith('Capital') ? '#12464c' : '#4a5a61')) })
    .bindPopup(`<b>${esc(p.n)}</b>${esc(p.k)}<br>${esc(p.s)}`)));
}
if ($('#pmap')) {
  const { map, bases } = baseMap('pmap');
  pinLayer(window.PINS || []).addTo(map);
  L.control.layers(bases, null, { position: 'topright' }).addTo(map);
}
if ($('#bigmap')) {
  const { map, bases } = baseMap('bigmap', 13);
  const B = [[39.96703381356374, -75.68430429370403], [40.05791035071976, -75.57745970346224]];
  const f10 = L.imageOverlay('../County/results/img/M01_p03.png', B, { opacity: .85 });
  const f100 = L.imageOverlay('../County/results/img/M01_p17.png', B, { opacity: .85 }).addTo(map);
  const DL = encodeURIComponent(JSON.stringify([{ id: 28, source: { type: 'mapLayer', mapLayerId: 28 }, drawingInfo: { showLabels: false } }]));
  const Fema = L.TileLayer.extend({ getTileUrl(c) { const s = this.getTileSize(), nw = c.scaleBy(s), se = nw.add(s), m = this._map;
    const a = L.CRS.EPSG3857.project(m.unproject(nw, c.z)), b = L.CRS.EPSG3857.project(m.unproject(se, c.z));
    return `https://hazards.fema.gov/arcgis/rest/services/public/NFHL/MapServer/export?bbox=${a.x},${b.y},${b.x},${a.y}&bboxSR=3857&imageSR=3857&size=${s.x},${s.y}&dynamicLayers=${DL}&transparent=true&format=png32&dpi=96&f=image`; } });
  const fema = new Fema('', { opacity: .5, attribution: 'FEMA NFHL', minZoom: 11 });
  const parks = L.layerGroup(Object.entries(window.PARKS || {}).map(([n, p]) => L.marker(p, { icon: dot('#5e8a3a') }).bindPopup(`<b>${esc(n)}</b>Township park`))).addTo(map);
  const stations = L.layerGroup(Object.entries(window.STATIONS || {}).map(([n, p]) => L.marker(p, { icon: dot('#18252b') }).bindPopup(`<b>${esc(n)}</b>SEPTA / Amtrak Keystone`))).addTo(map);
  const projects = pinLayer(window.PINS || []);
  const cams = L.layerGroup();
  camsReady.then(cs => cs.forEach(c => L.marker([c.lat, c.lon], { icon: dot('#e3a72f') }).bindPopup(`<a href="${esc(c.link)}" rel="noopener"><img src="${esc(c.image)}" width="${c.width}" height="${c.height}" alt="Traffic camera view" style="max-width:240px;height:auto"></a><br>${esc(c.label)}`).addTo(cams)));
  L.control.layers(bases, { 'Flood depth — 100-year storm (model)': f100, 'Flood depth — 10-year storm (model)': f10, 'FEMA flood zones': fema, 'Parks': parks, 'Train stations': stations, 'Development projects': projects, 'Traffic cameras': cams }, { position: 'topright', collapsed: window.innerWidth < 700 }).addTo(map);
  const leg = $('#mlegend'); const upd = () => { leg.hidden = !(map.hasLayer(f10) || map.hasLayer(f100)); };
  map.on('overlayadd overlayremove', upd);
}

/* ---------- homeowner guides: symptom picker ---------- */
const GT = {}; $$('.guide').forEach(g => { GT[g.id.slice(4)] = g.querySelector('h3').textContent; });
$$('.sym button').forEach(b => b.addEventListener('click', () => {
  const on = b.getAttribute('aria-pressed') !== 'true';
  $$('.sym button').forEach(x => x.setAttribute('aria-pressed', 'false'));
  $$('.guide, .gindex a').forEach(x => x.classList.remove('rec'));
  const plan = $('#plan'); if (!on) { plan.hidden = true; return; }
  b.setAttribute('aria-pressed', 'true');
  const ids = b.dataset.fix.split(' ');
  ids.forEach(id => { $('#fix-' + id).classList.add('rec'); const a = document.querySelector(`.gindex a[data-open="${id}"]`); if (a) a.classList.add('rec'); });
  plan.innerHTML = `<p>Do these in order:</p><ol>${ids.map(id => `<li><a href="#fix-${id}">${esc(GT[id])}</a></li>`).join('')}</ol>`; plan.hidden = false;
}));
