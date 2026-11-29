/* West Whiteland Stormwater — live widgets, storm dial, maps and charts. No build step. */
'use strict';
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
const LAT = 40.0227, LON = -75.6239; // township centroid
const getJSON = (u, o = {}) => fetch(u, o).then(r => { if (!r.ok) throw new Error(r.status); return r.json(); });
const REDUCED = matchMedia('(prefers-reduced-motion: reduce)').matches;
const FLOOD = (window.FLOOD_URL || $('#dial')) ? getJSON('data/flood.json') : null;
// NOAA Atlas 14 24-hour depths for the township (inches), used to describe forecast rain
const A14 = [[1, 2.7], [2, 3.25], [5, 4.08], [10, 4.76], [25, 5.75], [50, 6.58], [100, 7.47]];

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
function rainWords(inch) {
  if (inch < 0.05) return 'Dry';
  if (inch < A14[0][1] * 0.5) return 'Ordinary rain — well below a flood-making storm';
  let rp = null; for (const [y, d] of A14) if (inch >= d) rp = y;
  return rp ? `About a ${rp}-year, 24-hour storm` : 'Heavy, but below a 1-year storm';
}
if ($('#now')) {
  const t = $('#nowTime'); const tick = () => { t.textContent = new Date().toLocaleString('en-US', { weekday: 'short', hour: 'numeric', minute: '2-digit', timeZone: 'America/New_York' }); }; tick(); setInterval(tick, 30000);
  getJSON(`https://api.open-meteo.com/v1/forecast?latitude=${LAT}&longitude=${LON}&current=temperature_2m,weather_code,wind_speed_10m&hourly=precipitation&daily=temperature_2m_max,temperature_2m_min,precipitation_probability_max&temperature_unit=fahrenheit&wind_speed_unit=mph&precipitation_unit=inch&timezone=America%2FNew_York&forecast_days=2`)
    .then(j => {
      const c = j.current, d = j.daily;
      $('#wx').innerHTML = `<span class="t">${Math.round(c.temperature_2m)}°</span><span class="c"><b>${esc(WMO[c.weather_code] || '')}</b><small>High ${Math.round(d.temperature_2m_max[0])}° · Low ${Math.round(d.temperature_2m_min[0])}° · ${d.precipitation_probability_max[0]}% chance of rain · wind ${Math.round(c.wind_speed_10m)} mph</small></span>`;
      const now = Date.now(); let sum = 0;
      j.hourly.time.forEach((tm, i) => { const ms = new Date(tm).getTime(); if (ms >= now - 36e5 && ms < now + 24 * 36e5) sum += j.hourly.precipitation[i] || 0; });
      $('#rain24').textContent = sum < 0.01 ? 'None' : `${sum.toFixed(2)} in`;
      $('#rainCmp').textContent = rainWords(sum);
    }).catch(() => { $('#wx').innerHTML = '<span class="muted">Weather unavailable right now.</span>'; });
  getJSON(`https://api.weather.gov/alerts/active?point=${LAT},${LON}`, { headers: { Accept: 'application/geo+json' } }).then(j => {
    const a = (j.features || []).map(f => f.properties);
    if (!a.length) return;
    const el = $('#alerts'); el.hidden = false;
    el.innerHTML = a.slice(0, 2).map(p => `<a href="https://alerts.weather.gov/search?point=${LAT},${LON}">${esc(p.event)}</a> <span>until ${new Date(p.ends || p.expires).toLocaleString('en-US', { weekday: 'short', hour: 'numeric', minute: '2-digit' })}</span>`).join('<br>');
  }).catch(() => {});
  getJSON('https://waterservices.usgs.gov/nwis/iv/?format=json&sites=01480870&parameterCd=00065,00060&siteStatus=all').then(j => {
    const v = {}; j.value.timeSeries.forEach(ts => { const p = ts.variable.variableCode[0].value; v[p] = ts.values[0].value.slice(-1)[0]; });
    const st = v['00065'] ? `${(+v['00065'].value).toFixed(1)} ft` : '', q = v['00060'] ? `${Math.round(+v['00060'].value).toLocaleString()} cfs` : '';
    $('#river').innerHTML = [st, q].filter(Boolean).join(' · ') || 'unavailable';
  }).catch(() => { $('#river').textContent = 'unavailable'; });
}

/* ---------- storm dial (home) ---------- */
function countTo(el, to) {
  const from = parseFloat(el.textContent) || 0, dec = String(to).includes('.') ? 2 : 0;
  if (REDUCED || from === to) { el.textContent = dec ? to.toFixed(dec) : to; return; }
  const t0 = performance.now(), dur = 450;
  const step = t => { const k = Math.min(1, (t - t0) / dur), e = 1 - (1 - k) ** 3, v = from + (to - from) * e; el.textContent = dec ? v.toFixed(dec) : Math.round(v); if (k < 1) requestAnimationFrame(step); };
  requestAnimationFrame(step);
}
if ($('#dial') && FLOOD) FLOOD.then(F => {
  const by = Object.fromEntries(F.scen.map(s => [s.id, s]));
  $$('#dial .seg').forEach(b => b.addEventListener('click', () => {
    $$('#dial .seg').forEach(x => x.setAttribute('aria-pressed', 'false')); b.setAttribute('aria-pressed', 'true');
    const s = by[b.dataset.s]; $$('#dial [data-k]').forEach(el => countTo(el, s[el.dataset.k]));
  }));
});

/* ---------- Live traffic cameras (Windy, via the YugeWeather relay) ---------- */
function camGrid(el, cams) {
  if (!cams.length) { el.innerHTML = '<p class="muted">No cameras are reporting right now.</p>'; return; }
  el.innerHTML = cams.map(c => `<a class="cam" href="${esc(c.link)}" rel="noopener"><img src="${esc(c.image)}" width="${c.width}" height="${c.height}" alt="Traffic camera view, ${esc(c.label)}" loading="lazy"><span>${esc(c.label)}<small>Updated ${new Date(c.updated).toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' })}</small></span></a>`).join('');
}
const NEAR = [['Exton station', 40.0194, -75.6217], ['Exton Square Mall', 40.0315, -75.6236], ['Main Street at Exton', 40.0228, -75.628], ['Whitford', 40.0146, -75.6381],
  ['Rt 100 & Rt 113 area', 40.0465, -75.6335], ['Boot Rd', 40.0077, -75.6195], ['Exton Park', 40.0427, -75.6107], ['Rt 202 / Rt 100', 40.0021, -75.6164], ['Clover Mill Rd', 40.0175, -75.6403], ['Rt 30 Bypass', 40.0125, -75.648]];
function nearest(lat, lon) {
  let b = null, bd = 1e9; for (const [n, a, o] of NEAR) { const d = (a - lat) ** 2 + ((o - lon) * .77) ** 2; if (d < bd) { bd = d; b = n; } }
  return Math.sqrt(bd) * 111 < 1.6 ? 'Near ' + b : 'West Whiteland area';
}
let camsReady = null;
if ($('#camGrid') || window.FLOOD_URL) {
  camsReady = getJSON(`https://yugeweather.com/api/webcams?lat=${LAT}&lon=${LON}&radius=7&limit=20`).then(j =>
    (j.webcams || []).filter(c => (c.title || '').includes('West Whiteland')).map(c => ({ ...c, label: nearest(c.lat, c.lon) }))).catch(() => []);
  if ($('#camGrid')) camsReady.then(c => camGrid($('#camGrid'), c));
}

/* ---------- maps ---------- */
function esri(s, o = {}) { return L.tileLayer(`https://server.arcgisonline.com/ArcGIS/rest/services/${s}/MapServer/tile/{z}/{y}/{x}`, { maxZoom: 19, maxNativeZoom: 16, attribution: 'Basemap &copy; Esri, HERE, Garmin, &copy; OpenStreetMap contributors', ...o }); }
function baseMap(id, zoom = 13, opts = {}) {
  const map = L.map(id, { scrollWheelZoom: false, zoomControl: true, zoomSnap: .25, ...opts }).setView([LAT, LON], zoom);
  map.on('focus click', () => map.scrollWheelZoom.enable());
  const streets = L.layerGroup([esri('Canvas/World_Light_Gray_Base'), esri('Canvas/World_Light_Gray_Reference', { pane: 'shadowPane' })]).addTo(map);
  const sat = L.layerGroup([esri('World_Imagery', { maxNativeZoom: 19 }), esri('Reference/World_Transportation', { pane: 'shadowPane', opacity: .55 })]);
  const ready = fetch('data/boundary.geojson').then(r => r.json()).then(g => {
    const b = L.geoJSON(g, { interactive: false, style: { color: '#12464c', weight: 3, dashArray: '1 7', lineCap: 'round', fill: false } }).addTo(map);
    map.fitBounds(b.getBounds(), { padding: innerWidth < 600 ? [2, 2] : [12, 12] }); return b;
  });
  return { map, bases: { 'Light map': streets, 'Satellite': sat }, ready };
}
const icon = cls => L.divIcon({ className: '', html: `<div class="${cls}"></div>`, iconSize: [16, 16], iconAnchor: [8, 8] });
const xIcon = v => L.divIcon({ className: '', html: `<div class="xpin" style="background:${v >= 2 ? '#b8322b' : v >= .5 ? '#e3a72f' : '#8fa3a8'}"></div>`, iconSize: [14, 14], iconAnchor: [7, 7] });
const SUF = { RD: 'Rd', LA: 'Ln', DR: 'Dr', WY: 'Way', CI: 'Cir', PK: 'Pike', AV: 'Ave', BL: 'Blvd', CT: 'Ct', ST: 'St', BP: 'Bypass', PL: 'Pl', TR: 'Ter', HW: 'Hwy' };
const title = s => { const w = s.trim().split(/\s+/); return w.map((x, i) => ['EB', 'WB', 'NB', 'SB', 'RT', 'US', 'PA'].includes(x) ? x.replace('RT', 'Rt') : i === w.length - 1 && SUF[x] ? SUF[x] : x.charAt(0) + x.slice(1).toLowerCase()).join(' '); };
const FEMA = () => {
  const DL = encodeURIComponent(JSON.stringify([{ id: 28, source: { type: 'mapLayer', mapLayerId: 28 }, drawingInfo: { showLabels: false } }]));
  const F = L.TileLayer.extend({ getTileUrl(c) { const s = this.getTileSize(), nw = c.scaleBy(s), se = nw.add(s), m = this._map;
    const a = L.CRS.EPSG3857.project(m.unproject(nw, c.z)), b = L.CRS.EPSG3857.project(m.unproject(se, c.z));
    return `https://hazards.fema.gov/arcgis/rest/services/public/NFHL/MapServer/export?bbox=${a.x},${b.y},${b.x},${a.y}&bboxSR=3857&imageSR=3857&size=${s.x},${s.y}&dynamicLayers=${DL}&transparent=true&format=png32&dpi=96&f=image`; } });
  return new F('', { opacity: .5, attribution: 'FEMA NFHL', minZoom: 11 });
};

if ($('#fmap') && FLOOD) FLOOD.then(F => {
  const { map, bases } = baseMap('fmap', 13, { scrollWheelZoom: true });
  const by = Object.fromEntries(F.scen.map(s => [s.id, s]));
  let cur = '10yr-24-hr';
  const IV = window.IMGV || ''; const depth = L.imageOverlay(`img/flood/${cur}.png?v=${IV}`, F.bounds, { opacity: .85, interactive: false }).addTo(map);
  const xing = L.layerGroup().addTo(map);
  const ot = v => v === undefined ? '—' : v > -5 ? (v >= 0 ? '+' : '') + v.toFixed(1) + ' ft' : 'dry';
  const drawX = () => {
    xing.clearLayers();
    F.crossings.forEach(c => {
      const v = c.ot[cur]; if (v === undefined) return;
      const rows = F.scen.filter(s => s.hr === 24).map(s => `<tr><td>${s.rp}-year</td><td>${ot(c.ot[s.id])}</td></tr>`).join('');
      L.marker([c.lat, c.lon], { icon: xIcon(v), title: c.road }).bindPopup(`<b>${esc(c.road.trim() ? title(c.road) : 'Unnamed crossing')}</b>${esc(c.kind)} over ${esc(c.stream)}<table class="pop-t"><tr><td colspan=2>Water over the road, 24-hr storms</td></tr>${rows}</table>`).addTo(xing);
    });
  };
  const stats = () => {
    const s = by[cur];
    $('#mstats').innerHTML = `<p class="mstat-h">${esc(s.name)} · ${s.in} in of rain</p><div class="mstat"><div><b>${s.b15}</b><span>buildings with 1½ ft+ of water alongside</span></div><div><b>${s.b3}</b><span>with 3 ft+</span></div><div><b>${s.roads}</b><span>streets with 1 ft+ of water</span></div><div><b>${s.cx}</b><span>of ${F.cx_total} crossings under water</span></div></div>`;
  };
  const pick = id => { cur = id; depth.setUrl(`img/flood/${id}.png?v=${IV}`); $$('.mapside .seg').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.s === id))); drawX(); stats(); };
  $$('.mapside .seg').forEach(b => b.addEventListener('click', () => pick(b.dataset.s)));
  drawX(); stats();
  const areas = L.layerGroup((window.AREAS || []).filter(a => F.streets[a.k]).map(a => L.marker(F.streets[a.k], { icon: icon('apin') }).bindPopup(`<b>${esc(a.n)}</b>Stormwater Task Force problem area<br>${esc(a.s)}`))).addTo(map);
  const proj = L.layerGroup((window.PROJ || []).map(p => L.marker(p.p, { icon: icon('ppin') }).bindPopup(`<b>${esc(p.n)}</b>${esc(p.s)}<br>${esc(p.d)}<br><a href="projects.html">Project tracker</a>`)));
  const cams = L.layerGroup();
  if (camsReady) camsReady.then(cs => cs.forEach(c => L.marker([c.lat, c.lon], { icon: icon('ppin') }).bindPopup(`<a href="${esc(c.link)}" rel="noopener"><img src="${esc(c.image)}" width="${c.width}" height="${c.height}" alt="Traffic camera view" style="max-width:240px;height:auto"></a><br>${esc(c.label)}`).addTo(cams)));
  L.control.layers(bases, { 'Modeled flood depth': depth, 'Creek crossings': xing, 'Task Force problem areas': areas, 'Stormwater projects': proj, 'FEMA flood zones': FEMA(), 'Traffic cameras': cams }, { position: 'topright', collapsed: innerWidth < 900 }).addTo(map);
  // address search (Esri World Geocoder, limited to the township area)
  const GEO = 'https://geocode.arcgis.com/arcgis/rest/services/World/GeocodeServer/';
  const EXT = '-75.700,39.960,-75.555,40.070';
  const inp = $('#addr'), list = $('#addrList'), msg = $('#addrMsg');
  let mark = null, timer = null, sugg = [], active = -1;
  const close = () => { list.hidden = true; inp.setAttribute('aria-expanded', 'false'); active = -1; };
  const go = (lat, lon, label) => {
    close(); inp.value = label; msg.textContent = '';
    if (mark) mark.remove();
    mark = L.marker([lat, lon], { title: label }).addTo(map).bindPopup(`<b>${esc(label)}</b>`).openPopup();
    map.flyTo([lat, lon], 17, { duration: REDUCED ? 0 : .8 });
  };
  const pickAddr = sg => getJSON(`${GEO}findAddressCandidates?f=json&maxLocations=1&magicKey=${encodeURIComponent(sg.magicKey)}&SingleLine=${encodeURIComponent(sg.text)}`)
    .then(j => { const c = (j.candidates || [])[0]; if (!c) { msg.textContent = 'Address not found.'; return; } go(c.location.y, c.location.x, c.address.replace(/, (Pennsylvania|PA), \d{5}.*$/, '')); })
    .catch(() => { msg.textContent = 'Address search is unavailable right now.'; });
  const show = () => {
    list.innerHTML = sugg.map((x, i) => `<li role="option" id="ao${i}" aria-selected="${i === active}">${esc(x.text.replace(/, USA$/, ''))}</li>`).join('');
    list.hidden = !sugg.length; inp.setAttribute('aria-expanded', String(!!sugg.length));
    if (active >= 0) inp.setAttribute('aria-activedescendant', 'ao' + active); else inp.removeAttribute('aria-activedescendant');
  };
  inp.addEventListener('input', () => {
    clearTimeout(timer); const q = inp.value.trim(); msg.textContent = '';
    if (q.length < 3) { sugg = []; show(); return; }
    timer = setTimeout(() => getJSON(`${GEO}suggest?f=json&countryCode=USA&maxSuggestions=6&location=${LON},${LAT}&searchExtent=${EXT}&text=${encodeURIComponent(q)}`)
      .then(j => { sugg = (j.suggestions || []).filter(x => !x.isCollection); active = -1; show(); }).catch(() => {}), 220);
  });
  inp.addEventListener('keydown', e => {
    if (e.key === 'ArrowDown' && sugg.length) { active = (active + 1) % sugg.length; show(); e.preventDefault(); }
    else if (e.key === 'ArrowUp' && sugg.length) { active = (active - 1 + sugg.length) % sugg.length; show(); e.preventDefault(); }
    else if (e.key === 'Enter') { e.preventDefault(); const sg = sugg[active >= 0 ? active : 0]; if (sg) pickAddr(sg); else if (inp.value.trim()) msg.textContent = 'Choose an address from the list.'; }
    else if (e.key === 'Escape') close();
  });
  list.addEventListener('mousedown', e => { const li = e.target.closest('li'); if (li) { e.preventDefault(); pickAddr(sugg[+li.id.slice(2)]); } });
  inp.addEventListener('blur', () => setTimeout(close, 150));
  // expand the map to the full screen
  const wrap = $('.mapwrap'), btn = L.control({ position: 'topleft' });
  btn.onAdd = () => { const b = L.DomUtil.create('button', 'map-expand'); b.type = 'button'; b.setAttribute('aria-pressed', 'false'); b.title = 'Expand map'; b.innerHTML = '<span class="sr">Expand map</span><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/></svg>';
    L.DomEvent.disableClickPropagation(b);
    b.addEventListener('click', () => { const on = !wrap.classList.contains('full'); wrap.classList.toggle('full', on); document.body.classList.toggle('map-full', on); b.setAttribute('aria-pressed', String(on)); b.title = on ? 'Exit full screen' : 'Expand map';
      b.innerHTML = on ? '<span class="sr">Exit full screen</span><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 4v5H4M15 4v5h5M9 20v-5H4M15 20v-5h5"/></svg>' : '<span class="sr">Expand map</span><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/></svg>';
      setTimeout(() => map.invalidateSize(), 60); });
    document.addEventListener('keydown', e => { if (e.key === 'Escape' && wrap.classList.contains('full')) b.click(); });
    return b; };
  btn.addTo(map);
  map.attributionControl.addAttribution('Geocoding &copy; Esri');
});

if ($('#pmap')) {
  const { map, bases, ready } = baseMap('pmap');
  const col = { now: '#1f6b73', next: '#e3a72f', idea: '#8fa3a8', done: '#5e8a3a' };
  const pins = window.PINS || [], seen = {};
  const layer = L.featureGroup().addTo(map);
  pins.forEach(p => {
    const k = p.p[0].toFixed(4) + ',' + p.p[1].toFixed(4), n = seen[k] = (seen[k] || 0) + 1;
    const ang = n * 2.1, off = n > 1 ? 0.0012 : 0, pos = [p.p[0] + off * Math.sin(ang), p.p[1] + off * Math.cos(ang) * 1.3];
    const html = p.k === 'area' ? '<div class="apin"></div>' : `<div class="xpin big" style="background:${col[p.k]}"></div>`;
    L.marker(pos, { icon: L.divIcon({ className: '', html, iconSize: [18, 18], iconAnchor: [9, 9] }), title: p.n })
      .bindPopup(`<b>${esc(p.n)}</b>${esc(p.s)}<br><a href="#${esc(p.a)}">Details below</a>`).addTo(layer);
  });
  L.control.layers(bases, { 'FEMA flood zones': FEMA() }, { position: 'topright', collapsed: innerWidth < 700 }).addTo(map);
  ready.then(() => { if (pins.length) map.fitBounds(layer.getBounds().pad(.15), { maxZoom: 14 }); });
}

/* ---------- numbers charts ---------- */
if (window.SCEN && window.Chart) {
  Chart.defaults.font.family = "'Public Sans', system-ui, sans-serif"; Chart.defaults.color = '#4a5a61';
  const rows = window.SCEN, d24 = rows.filter(r => r[1] === 24).sort((a, b) => a[2] - b[2]), d6 = rows.filter(r => r[1] === 6).sort((a, b) => a[2] - b[2]);
  const labels = [2, 5, 10, 25, 100].map(y => y + '-year');
  const pick = (set, i) => labels.map(l => { const r = set.find(x => x[2] + '-year' === l); return r ? r[i] : null; });
  const opts = { maintainAspectRatio: false, plugins: { legend: { position: 'bottom', labels: { boxWidth: 12 } } }, scales: { x: { grid: { display: false } }, y: { beginAtZero: true, grid: { color: '#e6eae7' } } } };
  new Chart($('#bChart'), { type: 'bar', data: { labels, datasets: [
    { label: '24-hour storm, 1½ ft+', data: pick(d24, 3), backgroundColor: '#12464c', borderRadius: 4 },
    { label: '6-hour storm, 1½ ft+', data: pick(d6, 3), backgroundColor: '#6db3b8', borderRadius: 4 },
    { label: '24-hour storm, 3 ft+', data: pick(d24, 4), backgroundColor: '#e3a72f', borderRadius: 4 }] }, options: opts });
  new Chart($('#rChart'), { type: 'line', data: { labels, datasets: [
    { label: 'Streets, 24-hour', data: pick(d24, 5), borderColor: '#12464c', backgroundColor: '#12464c', spanGaps: true, tension: .25 },
    { label: 'Crossings over, 24-hour', data: pick(d24, 6), borderColor: '#b8322b', backgroundColor: '#b8322b', spanGaps: true, tension: .25 },
    { label: 'Streets, 6-hour', data: pick(d6, 5), borderColor: '#6db3b8', backgroundColor: '#6db3b8', borderDash: [5, 4], spanGaps: true, tension: .25 }] }, options: opts });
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
