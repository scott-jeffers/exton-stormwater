#!/usr/bin/env python3
"""Builds the West Whiteland stormwater site from data/*.json, tools/storm.py and the homeowner guides.
Run after tools/scrape.py (the GitHub Action does both)."""
import datetime as dt, html, json, os, re, sys, importlib.util, collections, calendar
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import storm as S

E = lambda s: html.escape(str(s), quote=True)
def load(n, d):
    try: return json.load(open(os.path.join(ROOT, 'data', n)))
    except Exception: return d

MEET = load('meetings.json', [])
SYNC = load('sync.json', {})
GEO = load('places.json', {})
FL = load('flood.json', {})
TODAY = dt.date.today()
V = TODAY.strftime('%Y%m%d') + 'b'
SC = {s['id']: s for s in FL.get('scen', [])}

NAV = [('flood-map.html', 'Flood map'), ('numbers.html', 'By the numbers'), ('projects.html', 'Projects'),
       ('funding.html', 'Funding'), ('task-force.html', 'Task Force'), ('at-home.html', 'At home'), ('about.html', 'About')]
TABS = [('index.html', 'Home', 'home'), ('flood-map.html', 'Map', 'map'), ('projects.html', 'Projects', 'flag'),
        ('at-home.html', 'At home', 'house'), ('more', 'More', 'more')]

ICONS = {
 'home': '<path d="M3 11l9-7 9 7v9a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z"/>',
 'house': '<path d="M4 10l8-6 8 6v10H4z"/><path d="M9 20v-5h6v5"/><path d="M2 12l2-2M22 12l-2-2"/>',
 'map': '<path d="M9 4l-6 2v14l6-2 6 2 6-2V4l-6 2z"/><path d="M9 4v14M15 6v14"/>',
 'more': '<circle cx="5" cy="12" r="1.6"/><circle cx="12" cy="12" r="1.6"/><circle cx="19" cy="12" r="1.6"/>',
 'flag': '<path d="M5 21V4M5 4h11l-2 4 2 4H5"/>', 'drop': '<path d="M12 3s6 6.5 6 11a6 6 0 0 1-12 0c0-4.5 6-11 6-11z"/>',
 'coin': '<circle cx="12" cy="12" r="8"/><path d="M14.5 9.5c-.5-1-1.5-1.5-2.5-1.5-1.4 0-2.5.8-2.5 2s1.1 1.7 2.5 2 2.5.8 2.5 2-1.1 2-2.5 2c-1 0-2-.5-2.5-1.5M12 6.5v11"/>',
 'people': '<circle cx="9" cy="8" r="3"/><circle cx="17" cy="9" r="2.4"/><path d="M3 20c0-3.3 2.7-6 6-6s6 2.7 6 6M15 14.5c3 0 6 1.8 6 5"/>',
 'search': '<circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/>', 'arrow': '<path d="M5 12h14M13 6l6 6-6 6"/>',
 'ext': '<path d="M14 4h6v6M20 4l-9 9M18 14v6H4V6h6"/>', 'doc': '<path d="M7 3h7l5 5v13H7z"/><path d="M14 3v5h5M10 13h6M10 17h6"/>',
}
def icon(n, cls='ic'):
    return f'<svg class="{cls}" viewBox="0 0 24 24" aria-hidden="true">{ICONS[n]}</svg>'

def money(n):
    if n is None: return '—'
    if abs(n) >= 1e6: return f'${n/1e6:.1f}M'
    if abs(n) >= 1e4: return f'${n/1e3:.0f}K'
    return f'${n:,.0f}'

def src(keys, cls='src'):
    out = []
    for k in keys:
        t, u = S.SRC[k]
        out.append(f'<a href="{E(u)}">{E(t)}</a>')
    return f'<p class="{cls}">Source: ' + '; '.join(out) + '</p>' if out else ''

def fmt_date(iso, wd=False):
    d = dt.date.fromisoformat(iso)
    return d.strftime(('%a, ' if wd else '') + '%b ') + str(d.day) + d.strftime(', %Y')

def third_wed(y, m):
    c = calendar.Calendar().itermonthdates(y, m)
    w = [d for d in c if d.month == m and d.weekday() == 2]
    return w[2]

def next_tf():
    fut = sorted(m['date'] for m in MEET if m['body'] == 'Stormwater Task Force' and m['date'] >= TODAY.isoformat())
    if fut:
        it = next(m for m in MEET if m['body'] == 'Stormwater Task Force' and m['date'] == fut[0])
        return fut[0], it.get('agenda')
    y, m = TODAY.year, TODAY.month
    d = third_wed(y, m)
    if d < TODAY:
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
        d = third_wed(y, m)
    return d.isoformat(), None

def page(fn, title, desc, body, active=None, extra_head='', scripts=''):
    nav = ''.join(f'<a href="{h}"{" aria-current=page" if h == active else ""}>{t}</a>' for h, t in NAV)
    tabs = ''.join(
        (f'<button type="button" class="tab" id="moreBtn" aria-expanded="false" aria-controls="moreSheet">{icon(i)}<span>{t}</span></button>' if h == 'more'
         else f'<a class="tab" href="{h}"{" aria-current=page" if h == (active or "index.html") else ""}>{icon(i)}<span>{t}</span></a>') for h, t, i in TABS)
    more = ''.join(f'<a href="{h}">{t}</a>' for h, t in NAV if h not in [x[0] for x in TABS])
    sync = SYNC.get('checked', '')
    doc = f'''<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{E(title)}</title><meta name="description" content="{E(desc)}">
<meta name="theme-color" content="#12464c"><link rel="icon" href="img/mark.svg">
<meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}"><meta property="og:image" content="img/og.jpg">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500..800&family=Public+Sans:ital,wght@0,400;0,500;0,600;0,700;1,400&display=swap" rel="stylesheet">
{extra_head}<link rel="stylesheet" href="assets/style.css?v={V}">
</head><body>
<a class="skip" href="#main">Skip to content</a>
<div class="unofficial" role="note">Independent, volunteer-built. <b>Not the official township website</b> — that’s <a href="https://www.westwhiteland.org">westwhiteland.org</a>.</div>
<header class="top"><div class="top-in">
<a class="brand" href="index.html" aria-label="West Whiteland Stormwater, home"><svg class="mark" viewBox="0 0 32 32" aria-hidden="true"><path d="M16 3s9 9.6 9 16a9 9 0 0 1-18 0C7 12.6 16 3 16 3z"/><path class="dot" d="M10.5 19.5c1.6 1.4 3.4 2 5.5 2s3.9-.6 5.5-2" fill="none" stroke-width="2.4" stroke-linecap="round"/></svg><span>West Whiteland<b>Stormwater</b></span></a>
<nav class="nav" aria-label="Main">{nav}</nav>
</div></header>
<main id="main">{body}</main>
<footer class="foot"><div class="wrap foot-in">
<div><p class="foot-brand">West Whiteland Stormwater</p>
<p>A volunteer-built guide to flooding and stormwater in West Whiteland Township, Chester County, Pennsylvania: flood model results, what the township and its Stormwater Task Force are working on, how projects could be funded, and what residents can do at home.</p>
<p><b>This is not the official township website.</b> For official business use <a href="https://www.westwhiteland.org">westwhiteland.org</a> or call 610-363-9525. To report a clogged storm inlet on a township road, call Public Works at <a href="tel:4848756020">484-875-6020</a>. Township documents are linked, not copied.</p></div>
<div><p class="foot-h">See</p><a href="flood-map.html">Flood map</a><a href="numbers.html">By the numbers</a><a href="../Dashboard/">Valley Creek Flood Watch</a><a href="../County/">Chester County Flood Atlas</a></div>
<div><p class="foot-h">Follow</p><a href="projects.html">Projects</a><a href="funding.html">Funding &amp; grants</a><a href="task-force.html">Stormwater Task Force</a><a href="at-home.html">At home</a><a href="about.html">About &amp; sources</a></div>
<p class="foot-meta">Task Force agendas last checked: <span>{E(sync or "first sync pending")}</span> · <a href="https://github.com/scott-jeffers/exton-stormwater/tree/main/WestWhiteland">Source code</a></p>
</div></footer>
<nav class="tabs" aria-label="Quick">{tabs}</nav>
<div class="sheet" id="moreSheet" hidden><div class="sheet-in"><p class="sheet-h">More</p>{more}</div></div>
{scripts}<script src="assets/app.js?v={V}"></script>
</body></html>'''
    open(os.path.join(ROOT, fn), 'w').write(doc)

LEAFLET_CSS = '<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">'
LEAFLET_JS = '<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>'
CHART_JS = '<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"></script>'

STORM_PICK = [('2yr-24-hr', '2-year'), ('5yr-24-hr', '5-year'), ('10yr-24-hr', '10-year'), ('100yr-24-hr', '100-year')]

def storm_dial(default='10yr-24-hr'):
    btns = ''.join(f'<button type="button" class="seg" data-s="{sid}" aria-pressed="{"true" if sid == default else "false"}">{E(lbl)}</button>' for sid, lbl in STORM_PICK)
    s = SC.get(default, {})
    return f'''<div class="dial" id="dial" data-default="{default}">
 <div class="dial-top"><p class="dial-q">If a</p><div class="segs" role="group" aria-label="Pick a storm">{btns}</div><p class="dial-q">storm hit West Whiteland…</p></div>
 <dl class="dial-nums">
  <div><dt>rain in 24 hours</dt><dd><b data-k="in">{s.get("in", "")}</b> in</dd></div>
  <div><dt>buildings with 1½ ft+ of water against a wall</dt><dd><b data-k="b15">{s.get("b15", "")}</b></dd></div>
  <div><dt>streets with a foot or more of water</dt><dd><b data-k="roads">{s.get("roads", "")}</b></dd></div>
  <div><dt>creek crossings with water over the road</dt><dd><b data-k="cx">{s.get("cx", "")}</b></dd></div>
 </dl>
 <p class="fine dial-note">From a volunteer HEC-RAS model of the Valley Creek watershed (NOAA Atlas 14 rain, storm sewers included), counted inside the township line. A planning tool, not an official flood map. <a href="numbers.html">How these are counted</a></p>
</div>'''

# ------------------------------------------------------------------ pages
def build_home():
    nd, na = next_tf()
    tl = ''.join(f'<li><time datetime="{d}">{fmt_date(d)}</time><a href="task-force.html#t{d}"><b>{E(h)}</b></a></li>' for d, h, _, _ in S.TF_TIMELINE[:4])
    now_p = [p for p in S.PROJECTS if p[1] in ('now', 'next')][:4]
    pj = ''.join(f'<li><span class="st st-{p[1]}">{S.STATUS[p[1]]}</span><b>{E(p[0])}</b><small>{E(p[2])}{(" · " + money(p[3])) if p[3] else ""}</small></li>' for p in now_p)
    open_f = [f for f in S.FUNDING if 'open now' in f[5].lower() or 'Next:' in f[5]]
    fd = ''.join(f'<li><b>{E(f[0])}</b><span>{E(f[5])}</span></li>' for f in open_f[:3])
    s100, s10 = SC.get('100yr-24-hr', {}), SC.get('10yr-24-hr', {})
    body = f'''
<section class="hero water"><div class="wrap hero-in">
 <div class="hero-copy">
  <p class="eyebrow">West Whiteland Township · Exton, Chester County</p>
  <h1>Where the water goes.</h1>
  <p class="lede">West Whiteland sits at the top of Valley Creek, on limestone, under a lot of pavement. This site puts the township’s flood model, its stormwater projects and the money to pay for them in one place — for neighbors and for the people planning the fixes.</p>
  <p class="hero-cta"><a class="btn btn-gold" href="flood-map.html">Check your street</a> <a class="btn btn-line" href="projects.html">What’s being done</a></p>
 </div>
 <div class="now" id="now" aria-live="polite">
  <div class="now-head"><p>Right now</p><time id="nowTime"></time></div>
  <div class="now-wx" id="wx"><span class="muted">Loading weather…</span></div>
  <div class="now-alert" id="alerts" hidden></div>
  <dl class="now-grid">
   <div><dt>Rain expected, next 24 hours</dt><dd id="rain24">—</dd><small id="rainCmp"></small></div>
   <div><dt>Brandywine below Downingtown, where Valley Creek ends up</dt><dd id="river">—</dd></div>
  </dl>
  <a class="now-link" href="../Dashboard/">Live rain, radar and gauges: Valley Creek Flood Watch {icon("arrow")}</a>
 </div>
</div></section>

<section class="wrap block">{storm_dial()}</section>

<section class="wrap block paths">
 <a class="path" href="flood-map.html"><img src="img/flood/thumb.jpg" alt="" loading="lazy"><span><b>Is my street at risk?</b>Pick a storm and see modeled water depth on every street, culvert and bridge in the township.</span></a>
 <a class="path" href="projects.html"><img src="img/cvt.jpg" alt="" loading="lazy"><span><b>What is the township doing?</b>{len([p for p in S.PROJECTS if p[1] != "done"])} stormwater projects and plans, from the Miller Park stream restoration to the 10-year capital plan.</span></a>
 <a class="path" href="at-home.html"><img src="img/downspout.jpg" alt="" loading="lazy"><span><b>What can I do at home?</b>Five step-by-step fixes, from free to a weekend project, for wet basements and soggy yards.</span></a>
</section>

<section class="wrap block split">
 <div class="panel"><div class="panel-h"><h2 class="h3">Stormwater Task Force</h2><a href="task-force.html">Everything it has worked on</a></div>
  <p class="next"><span>Next meeting</span><b>{fmt_date(nd, True)}, 5:00 p.m.</b>{(' <a href="' + E(na) + '">Agenda</a>') if na else ' <small>Third Wednesday · Township Building and Zoom · agenda usually posted about five days ahead</small>'}</p>
  <ul class="tl-mini">{tl}</ul></div>
 <div class="panel"><div class="panel-h"><h2 class="h3">In motion</h2><a href="projects.html">Project tracker</a></div><ul class="pj-mini">{pj}</ul></div>
</section>

<section class="band"><div class="wrap band-in">
 <div><p class="eyebrow light">The deadline that drives the next two years</p><p class="big-num">June 30, 2027</p><p>The state’s stormwater permit requires West Whiteland to cut sediment washing into its streams by 10% by this date. The plan is a stream restoration at Miller Park — about $3.6 million to design and build.</p><a class="btn btn-gold" href="funding.html">How it could be paid for</a></div>
 <div class="band-list"><p class="band-h">Grant windows to watch</p><ul>{fd}</ul></div>
</div></section>

<section class="wrap block split top-al">
 <div class="panel flood-card"><h2 class="h3">A bigger storm is a different town</h2><p>In the modeled <b>10-year</b> storm, {s10.get("b15", "—")} buildings have 1½ ft or more of water against a wall and {s10.get("cx", "—")} creek crossings go under. In the <b>100-year</b> storm it is {s100.get("b15", "—")} buildings and {s100.get("cx", "—")} crossings.</p><a class="btn" href="numbers.html">See all the numbers</a></div>
 <figure class="panel photo"><img src="img/flood/thumb-wide.jpg" alt="Map of modeled 100-year flood depth across West Whiteland, darkest along Valley Creek and its tributaries" loading="lazy"><figcaption>Modeled depth in the 100-year, 24-hour storm. Darker blue is deeper.</figcaption></figure>
</section>

<section class="wrap block" id="cams"><div class="panel-h"><h2 class="h2">Eyes on the road</h2><p class="fine">PennDOT traffic cameras in the township, via <a href="https://www.windy.com/webcams">Windy</a>. Handy during a storm to see standing water before you drive. Tap one for the full view.</p></div>
 <div class="cams" id="camGrid"><p class="muted">Loading cameras…</p></div></section>

<section class="wrap block pride">
 <figure><img src="img/thomas-mill.jpg" alt="Thomas Mill, a stone and red-painted mill building on the National Register" loading="lazy"></figure>
 <div><h2 class="h2">A creek town before it was a crossroads</h2>
 <p>West Whiteland’s stone mills, Thomas Mill among them, ran on its creeks. Valley Creek now carries the runoff from Route 30, Route 100, the Exton malls and a century of neighborhoods. Most of it reaches the East Branch of the Brandywine near Downingtown.</p>
 <a class="btn" href="about.html">About this site</a></div>
</section>'''
    page('index.html', 'West Whiteland Stormwater — flood maps, projects and funding', 'Volunteer-built guide to flooding and stormwater in West Whiteland Township (Exton, PA): flood model, projects, Stormwater Task Force, grants and homeowner fixes.', body, 'index.html')

def build_map():
    segs = ''.join(f'<button type="button" class="seg" data-s="{s["id"]}" aria-pressed="{"true" if s["id"] == "10yr-24-hr" else "false"}">{s["rp"]}-yr</button>' for s in FL['scen'] if s['hr'] == 24)
    segs6 = ''.join(f'<button type="button" class="seg" data-s="{s["id"]}" aria-pressed="false">{s["rp"]}-yr</button>' for s in FL['scen'] if s['hr'] == 6)
    streets = ''.join(f'<option value="{E(street_name(n))}"></option>' for n in sorted(FL['streets']) if n.strip())
    areas = [{'n': a[0], 's': a[1], 'k': a[3]} for a in S.TF_AREAS if a[3]]
    projs = []
    for p in S.PROJECTS:
        loc = p[7]
        if isinstance(loc, str) and loc.startswith('xing:'):
            road = loc[5:]; x = next((c for c in FL['crossings'] if c['road'] == road), None)
            pos = [x['lat'], x['lon']] if x else None
        elif isinstance(loc, str): pos = GEO.get(loc)
        else: pos = loc
        if pos: projs.append({'n': p[0], 's': S.STATUS[p[1]], 'd': p[5], 'p': pos})
    body = f'''<section class="maphead"><div class="wrap"><h1 class="h2">Flood map</h1>
<p class="sub">Pick a storm to see where water stands at its deepest. Search for your street, or tap a crossing to see how far over the road the water gets.</p></div></section>
<div class="mapwrap">
 <aside class="mapside" aria-label="Map controls">
  <div class="ctl"><p class="ctl-h">24-hour storms</p><div class="segs" role="group" aria-label="24-hour storms">{segs}</div>
   <p class="ctl-h">6-hour storms (summer downpours)</p><div class="segs" role="group" aria-label="6-hour storms">{segs6}</div></div>
  <div class="ctl" id="mstats"></div>
  <div class="ctl"><label class="ctl-h" for="street">Find a street</label>
   <div class="ask small">{icon("search")}<input id="street" list="streetList" placeholder="e.g. Ship Rd, Katie Way" autocomplete="off"></div><datalist id="streetList">{streets}</datalist>
   <div id="streetOut" class="streetout" aria-live="polite"></div></div>
  <div class="ctl legend"><p class="ctl-h">Modeled water depth</p><div class="ramp" aria-hidden="true"></div><div class="ramp-l"><span>0.5 ft</span><span>3 ft</span><span>6 ft+</span></div>
   <p class="lg-row"><i class="lgx x0"></i>Crossing stays dry <i class="lgx x1"></i>½–2 ft over road <i class="lgx x2"></i>2 ft+</p></div>
  <p class="fine">Volunteer HEC-RAS model, 1-meter USGS lidar, storm pipes included. Isolated puddles smaller than about a quarter acre are hidden so the real flood paths stand out (the counts above still include them). Screening only — check FEMA maps and the township for official flood zones.</p>
 </aside>
 <div id="fmap" class="map fmap" aria-label="Flood depth map of West Whiteland"></div>
</div>'''
    page('flood-map.html', 'Flood map — West Whiteland Stormwater', 'Modeled flood depth on every West Whiteland street for 2- to 100-year storms, with creek crossings and FEMA zones.', body, 'flood-map.html',
         extra_head=LEAFLET_CSS,
         scripts=f'{LEAFLET_JS}<script>window.FLOOD_URL="data/flood.json";window.AREAS={json.dumps(areas)};window.PROJ={json.dumps(projs)};</script>')

def build_numbers():
    sc = FL['scen']
    rows = ''.join(f'<tr><th scope="row">{E(s["name"])}</th><td>{s["in"]}</td><td>{s["b15"]:,}</td><td>{s["b3"]:,}</td><td>{s["roads"]}</td><td>{s["cx"]} of {FL["cx_total"]}</td></tr>' for s in sorted(sc, key=lambda s: (s['hr'], s['rp'])))
    k10, k100 = '10yr-24-hr', '100yr-24-hr'
    cx = FL['crossings'][:15]
    def ot(v):
        if v is None: return '—'
        return f'<span class="ot {"ot2" if v >= 2 else "ot1" if v >= .5 else "ot0"}">{("+" if v > 0 else "")}{v:.1f} ft</span>' if v > -5 else '<span class="ot ot0">dry</span>'
    crow = ''.join(f'<tr><th scope="row">{E(street_name(c["road"]) if c["road"].strip() else "Unnamed driveway or path")}</th><td>{E(c["stream"])}</td><td>{E(c["kind"])}</td><td>{ot(c["ot"].get("2yr-24-hr"))}</td><td>{ot(c["ot"].get(k10))}</td><td>{ot(c["ot"].get(k100))}</td></tr>' for c in cx)
    rd = sorted(FL['roads'], key=lambda r: -r['len'])[:15]
    rrow = ''.join(f'<tr><th scope="row">{E(street_name(r["name"]))}</th><td>{"yes" if "10yr-24-hr" in r["d"] else "—"}</td><td>{r["len"]:,} ft</td></tr>' for r in rd)
    chart = json.dumps([[s['name'].replace(' storm', ''), s['hr'], s['rp'], s['b15'], s['b3'], s['roads'], s['cx']] for s in sc])
    body = f'''<section class="pagehead"><div class="wrap"><h1>By the numbers</h1><p class="lede">What the Valley Creek flood model says about West Whiteland, storm by storm — counted only inside the township line.</p></div></section>
<div class="wrap block">
<div class="kpis"><div><p class="big-num">{SC[k100]["b15"]}</p><p>buildings with 1½ ft+ of water alongside in the 100-year, 24-hour storm</p></div><div><p class="big-num">{SC[k10]["b15"]}</p><p>in the 10-year, 24-hour storm</p></div><div><p class="big-num">{SC[k100]["cx"]}</p><p>of {FL["cx_total"]} creek crossings go under in the 100-year storm</p></div><div><p class="big-num">{SC[k100]["roads"]}</p><p>streets with 1 ft+ of water somewhere along them</p></div></div>
<div class="split">
 <div class="panel"><h2 class="h3">Buildings with water against a wall</h2><div class="chart"><canvas id="bChart" role="img" aria-label="Buildings with modeled water alongside, by storm"></canvas></div><p class="fine">Water depth on the ground next to the building, not inside. A building with 1½ ft alongside may still stay dry if its floor is raised; one with less can still get a wet basement.</p></div>
 <div class="panel"><h2 class="h3">Streets and crossings</h2><div class="chart"><canvas id="rChart" role="img" aria-label="Streets and crossings flooded, by storm"></canvas></div><p class="fine">A street counts if at least 50 ft of it has a foot of water or more. A crossing counts if water is half a foot or more over the road.</p></div>
</div>
<section class="block"><h2 class="h3">Every storm we modeled</h2><div class="tablewrap"><table class="money"><thead><tr><th scope="col">Storm</th><th scope="col">Rain (in)</th><th scope="col">Buildings, 1½ ft+</th><th scope="col">Buildings, 3 ft+</th><th scope="col">Streets, 1 ft+</th><th scope="col">Crossings over</th></tr></thead><tbody>{rows}</tbody></table></div>
<p class="fine">A “10-year storm” has a 10% chance of happening in any year; a 100-year storm, 1%. Over a 30-year mortgage, the chance of at least one 100-year storm is about 26%. Ida (September 2021) dropped roughly 5½–6½ inches on the Brandywine headwaters in about six hours — more than the 100-year, 6-hour storm modeled here (5.0 in).</p></section>
<section class="block"><h2 class="h3">Crossings that go under first</h2><p class="sub">Bridges and culverts in the township where the model puts water over the road, deepest in the 100-year storm first. These are good candidates for the township’s problem list — and for grant applications that need documented flooding.</p>
<div class="tablewrap"><table class="money"><thead><tr><th scope="col">Road</th><th scope="col">Stream</th><th scope="col">Type</th><th scope="col">2-yr</th><th scope="col">10-yr</th><th scope="col">100-yr</th></tr></thead><tbody>{crow}</tbody></table></div>
<p class="fine">Water depth over the lowest point of the road at the crossing, 24-hour storms. “DEM flow path” means a channel found in the lidar that isn’t a named stream. Overtopping numbers depend on culvert sizes, some of which are estimated; field checks come first.</p></section>
<section class="block"><h2 class="h3">Streets with the most water on them</h2><p class="sub">Total length with a foot or more of water in the 100-year storm. State roads (Route 30, Route 100, Ship Road and others) belong to PennDOT.</p>
<div class="tablewrap narrow"><table class="money"><thead><tr><th scope="col">Street</th><th scope="col">Also in the 10-yr storm?</th><th scope="col">Length under 1 ft+</th></tr></thead><tbody>{rrow}</tbody></table></div></section>
<section class="block split">
 <div class="panel"><h2 class="h3">How the model works</h2><ul class="plain"><li><b>Rain on a grid.</b> NOAA Atlas 14 rainfall for each storm falls on every cell of a 1-meter USGS lidar surface, and HEC-RAS 2D routes it downhill.</li><li><b>Pipes included.</b> 2,383 storm pipes and 199 road crossings, from county and township mapping; some pipe sizes and depths are estimated.</li><li><b>Checked where it can be.</b> The same method, run county-wide, lands within a few percent of USGS flood-frequency flows at the Coatesville and Modena gauges. Valley Creek itself has no active stream gauge, so local results rest on the method and on field reports.</li></ul></div>
 <div class="panel warn"><h2 class="h3">What it can’t tell you</h2><ul class="plain"><li>Whether water gets <i>inside</i> a building — floor heights aren’t in the model.</li><li>Sinkholes, clogged inlets or a blocked culvert on the day.</li><li>Your flood insurance zone. FEMA’s maps are the official ones; see the FEMA layer on the <a href="flood-map.html">map</a>.</li></ul><p><a href="../Dashboard/">Valley Creek Flood Watch</a> runs the same model against the live rain forecast.</p></div>
</section></div>'''
    page('numbers.html', 'By the numbers — West Whiteland Stormwater', 'Buildings, streets and creek crossings in West Whiteland flooded in each modeled storm, from 2-year to 100-year.', body, 'numbers.html',
         scripts=f'{CHART_JS}<script>window.SCEN={chart};</script>')

SUF = {'RD': 'Rd', 'LA': 'Ln', 'DR': 'Dr', 'WY': 'Way', 'CI': 'Cir', 'PK': 'Pike', 'AV': 'Ave', 'BL': 'Blvd', 'CT': 'Ct', 'ST': 'St', 'BP': 'Bypass', 'PL': 'Pl', 'TR': 'Ter', 'HWY': 'Hwy', 'HW': 'Hwy'}
def street_name(n):
    w = n.split()
    out = [SUF.get(x, x if x in ('EB', 'WB', 'NB', 'SB', 'RT', 'US', 'PA') else x.capitalize()) if i == len(w) - 1 or x in ('EB', 'WB', 'NB', 'SB', 'RT') else x.capitalize() for i, x in enumerate(w)]
    return ' '.join(out).replace('Rt ', 'Rt ').replace('Eb ', 'EB ').replace('Wb ', 'WB ')

def place_pos(loc):
    if isinstance(loc, str) and loc.startswith('xing:'):
        x = next((c for c in FL['crossings'] if c['road'] == loc[5:]), None); return [x['lat'], x['lon']] if x else None
    if isinstance(loc, str): return GEO.get(loc)
    return loc

def build_projects():
    groups = [('now', 'Underway'), ('next', 'Planned'), ('idea', 'Options on the table'), ('done', 'Done')]
    secs = []
    for k, t in groups:
        ps = [p for p in S.PROJECTS if p[1] == k]
        if not ps: continue
        cards = ''.join(f'''<li class="pcard"><div class="pc-top"><span class="st st-{p[1]}">{S.STATUS[p[1]]}</span><span class="pc-when">{E(p[2])}</span></div>
<h3 class="h4">{E(p[0])}</h3><p>{E(p[5])}</p>
<dl class="pc-dl"><div><dt>Cost</dt><dd>{money(p[3])}</dd></div><div><dt>Funding</dt><dd>{E(p[4])}</dd></div></dl>{src(p[6])}</li>''' for p in ps)
        secs.append(f'<section class="block" id="g-{k}"><h2 class="h3">{t} <span class="count">{len(ps)}</span></h2><ul class="pgrid">{cards}</ul></section>')
    pins = [{'n': p[0], 's': S.STATUS[p[1]], 'k': p[1], 'p': place_pos(p[7])} for p in S.PROJECTS if place_pos(p[7])]
    areas = ''.join(f'<li><b>{E(a[0])}</b><span>{E(a[1])}</span>{src([a[2]])}</li>' for a in S.TF_AREAS)
    body = f'''<section class="pagehead"><div class="wrap"><h1>Projects</h1><p class="lede">Every stormwater project and plan we could find in the township’s public record — what it is, where it stands, what it costs and who pays. Status is as of the most recent public document; the source is linked on each card.</p></div></section>
<div class="wrap block">
<div class="mapbox small"><div id="pmap" class="map" aria-label="Map of stormwater projects"></div></div>
<nav class="chips" aria-label="Jump to">{"".join(f'<a href="#g-{k}">{t}</a>' for k, t in groups)}<a href="#areas">Problem areas</a></nav>
{"".join(secs)}
<section class="block" id="areas"><h2 class="h3">Problem areas the Task Force is tracking</h2><p class="sub">Neighborhood-level areas named in public Task Force packets. House numbers are left out on purpose; the township’s full site list is in the linked agenda packets.</p><ul class="arealist">{areas}</ul></section>
<section class="block"><h2 class="h3">Bigger picture</h2><div class="split">
<div class="panel"><h3 class="h4">Brandywine Flood Study (2025)</h3><p>The regional study by the Brandywine Conservancy, CCWRA and the University of Delaware looked at bridges, culverts, dams and basins across the watershed, and flagged bridge work along Valley Creek. It also found that retrofitting basins helps locally but does little for the big river floods downstream.</p>{src(["bfs"])}</div>
<div class="panel"><h3 class="h4">Something missing?</h3><p>If you know of a stormwater project, study or grant that isn’t here, <a href="https://github.com/scott-jeffers/exton-stormwater/issues">tell us</a> with a link to the public document and we’ll add it.</p></div>
</div></section>
</div>'''
    page('projects.html', 'Stormwater projects — West Whiteland Stormwater', 'Past, current and planned stormwater and flood projects in West Whiteland Township, with costs, funding and sources.', body, 'projects.html',
         extra_head=LEAFLET_CSS, scripts=f'{LEAFLET_JS}<script>window.PINS={json.dumps(pins)};</script>')

def build_funding():
    kinds = [('state', 'State programs'), ('federal', 'Federal programs'), ('county', 'County and resident programs')]
    secs = []
    for k, t in kinds:
        rows = ''.join(f'''<li class="fcard"><h3 class="h4"><a href="{E(f[7])}">{E(f[0])}</a></h3><p class="f-ag">{E(f[1])}</p><p>{E(f[2])}</p>
<dl class="pc-dl"><div><dt>Size</dt><dd>{E(f[3])}</dd></div><div><dt>Match</dt><dd>{E(f[4])}</dd></div><div class="wide"><dt>When</dt><dd>{E(f[5])}</dd></div><div class="wide"><dt>Good fit for</dt><dd>{E(f[6])}</dd></div></dl></li>''' for f in S.FUNDING if f[8] == k)
        secs.append(f'<section class="block"><h2 class="h3">{t}</h2><ul class="fgrid">{rows}</ul></section>')
    local = ''.join(f'<li><b>{E(l[0])}</b><span>{E(l[1])}</span>{src([l[2]]) if l[2] else ""}</li>' for l in S.LOCAL)
    match = ''.join(f'<tr><th scope="row">{E(m[0])}</th><td>{E(m[1])}</td></tr>' for m in S.MATCH)
    fee = ''.join(f'<a href="{E(u)}">{E(t)}</a>; ' for t, u in S.FEE_SRC).rstrip('; ')
    body = f'''<section class="pagehead"><div class="wrap"><h1>Funding &amp; grants</h1><p class="lede">Stormwater projects are expensive and most townships pay for the big ones with stacked grants. Here is what’s out there for West Whiteland, when it opens, and which project it fits. Deadlines change — always check the program page.</p></div></section>
<div class="wrap block">
<section class="block"><h2 class="h3">What could pay for what</h2><div class="tablewrap"><table class="money match"><thead><tr><th scope="col">Project</th><th scope="col">Funding stack to explore</th></tr></thead><tbody>{match}</tbody></table></div>
<p class="fine">Suggestions from this site, not township decisions. Grant programs score higher when a project has documented flooding, a permit deadline, a local match and partners — the flood model and the PRP deadline help with the first two.</p></section>
{"".join(secs)}
<section class="block"><h2 class="h3">Money the township controls</h2><ul class="arealist">{local}</ul><p class="fine">On the stormwater-fee ruling: {fee}.</p></section>
<section class="block panel"><h2 class="h3">Using the model in a grant application</h2><p>FEMA and state programs want evidence: how often a road floods, how many buildings are exposed, what a fix would change. The model behind this site can produce before-and-after runs for a proposed culvert or restoration, building counts by storm, and maps for an application. Ask through the <a href="task-force.html">Stormwater Task Force</a>.</p></section>
</div>'''
    page('funding.html', 'Funding & grants — West Whiteland Stormwater', 'Grants and funding options for West Whiteland stormwater projects: DEP Growing Greener, CFA, PENNVEST, DCNR, FEMA and more.', body, 'funding.html')

def build_taskforce():
    facts = ''.join(f'<div><dt>{E(t)}</dt><dd>{E(d)}{(" " + "<a href=" + chr(34) + E(S.SRC[s][1]) + chr(34) + ">source</a>") if s else ""}</dd></div>' for t, d, s in S.TF_FACTS)
    tl = ''.join(f'<li id="t{d}"><time datetime="{d}">{fmt_date(d)}</time><div><h3 class="h4">{E(h)}</h3><p>{E(w)}</p>{src(ks)}</div></li>' for d, h, w, ks in S.TF_TIMELINE)
    sw = sorted([m for m in MEET if m['body'] == 'Stormwater Task Force'], key=lambda m: m['date'], reverse=True)
    rows = ''.join(f'<li><time datetime="{m["date"]}">{fmt_date(m["date"])}</time><span>{"Canceled" if "cancel" in m["title"].lower() else ""}</span><a href="{E(m["agenda"])}">Agenda</a>{("<a href=" + chr(34) + E(m["minutes"]) + chr(34) + ">Minutes</a>") if m.get("minutes") else "<span class=muted>No minutes posted</span>"}</li>' for m in sw)
    nd, na = next_tf()
    body = f'''<section class="pagehead"><div class="wrap"><h1>Stormwater Task Force</h1><p class="lede">A group of resident volunteers and township staff that the Board of Supervisors set up in 2024 to work through West Whiteland’s stormwater problems and find the money to fix them. Here is what it has taken on, meeting by meeting.</p></div></section>
<div class="wrap block">
<dl class="facts">{facts}<div><dt>Next meeting</dt><dd><b>{fmt_date(nd, True)}, 5:00 p.m.</b>{(" <a href=" + chr(34) + E(na) + chr(34) + ">Agenda</a>") if na else " — agenda usually posted about five days ahead."}</dd></div></dl>
<section class="block"><h2 class="h3">What it has worked on</h2><p class="sub">Summaries in our own words from the township’s agenda packets and minutes, and from CitizenPortal’s AI-written meeting summaries (linked so you can check them). When in doubt, the official minutes win. The township posts its minutes as scanned images, so recent entries without a CitizenPortal summary are taken from the agenda only.</p><ol class="timeline">{tl}</ol></section>
<section class="block split">
 <div class="panel"><h2 class="h3">How to take part</h2><ol class="plain num"><li>Check the agenda — it’s posted in the township’s <a href="https://www.westwhiteland.org/AgendaCenter">Agenda Center</a> a few days before.</li><li>Come to the Township Building, 101 Commerce Dr., or join on the Zoom link printed on the agenda.</li><li>Speak during public comment, or email comments to the township beforehand.</li><li>Report a flooding problem to Public Works at <a href="tel:4848756020">484-875-6020</a> so it gets on the list.</li></ol></div>
 <div class="panel"><h2 class="h3">Meeting record</h2><p class="fine">Every Task Force agenda and set of minutes in the Agenda Center, newest first. Checked daily.</p><ul class="mrec">{rows}</ul></div>
</section></div>'''
    page('task-force.html', 'Stormwater Task Force — West Whiteland Stormwater', 'What West Whiteland’s Stormwater Task Force has worked on since 2024, with agendas, minutes and sources.', body, 'task-force.html')

def build_athome():
    gpath = os.path.join(ROOT, 'tools', 'guides.py')
    spec = importlib.util.spec_from_file_location('guides', gpath); g = importlib.util.module_from_spec(spec); spec.loader.exec_module(g)
    for x in g.G: x['done'] = None
    gh = g.build().replace('<!-- GUIDES:START -->', '').replace('<h2>Five fixes, from free to a weekend project</h2>', '<h2 class="h2">Five fixes at home, from free to a weekend project</h2>')
    gh = re.sub(r'report it to the borough instead', 'report it to the township instead', gh)
    gh = gh.replace('or near the levee', 'or right next to a creek').replace('Morrisville yards', 'West Whiteland yards').replace('Chapter 370', 'Chapter 270, Stormwater Management').replace('the borough', 'the township')
    body = f'''<section class="pagehead flood-head"><div class="wrap"><h1>At home</h1><p class="lede">A lot of West Whiteland’s stormwater starts on our own roofs and driveways. Most wet basements and soggy yards can be helped with simple fixes — and in limestone country, sending water to the right place matters.</p></div></section>
<div class="wrap block split">
 <div class="panel"><h2 class="h3">Get help paying for it</h2><p>Chester County’s <b>Catch the Rain</b> program gives rebates to property owners who add rain barrels, rain gardens and similar practices.</p>{src(["catchrain"])}<p>Planning something bigger? A stormwater / grading permit is needed when you move earth or add hard surfaces — <a href="https://www.westwhiteland.org/502/StormwaterGrading-Permit-Application">township permit page</a>.</p></div>
 <div class="panel warn"><h2 class="h3">When water rises</h2><ul class="plain"><li><b>Turn around, don’t drown.</b> Six inches of moving water can knock you down; twelve can float a car.</li><li>Sign up for <a href="https://www.westwhiteland.org/294/Code-Red">Code Red alerts</a>.</li><li>Never enter a flooded basement until the power is off.</li><li>Homeowners insurance doesn’t cover floods, and flood policies usually take 30 days to start.</li><li>Report a clogged inlet on a township road: <a href="tel:4848756020">484-875-6020</a>.</li></ul></div>
</div>
<div class="wrap"><div class="panel limestone"><h2 class="h3">Living on limestone</h2><p>Much of the township sits on carbonate rock (karst). Water concentrated in one spot — a downspout dumping into the same patch of lawn, a leaking pipe, a new dry well — can open a sinkhole. Spread roof water out over a wide area, keep it away from foundations, and ask the township before building anything that soaks water into the ground. Chapter 270 addresses karst (carbonate) geology.</p>{src(["ord475"])}</div></div>
<div class="guides-wrap">{gh}</div>'''
    page('at-home.html', 'At home — West Whiteland Stormwater', 'Step-by-step stormwater fixes for West Whiteland homeowners: gutters, downspouts, grading, sump pumps and rain gardens.', body, 'at-home.html')

def build_about():
    try: cr = json.load(open(os.path.join(ROOT, 'img', 'credits.json')))
    except Exception: cr = []
    crs = ''.join(f'<li>{E(c["title"])} — {E(c["author"])}, <a href="{E(c["licurl"] or c["source"])}">{E(c["license"])}</a>, via <a href="{E(c["source"])}">Wikimedia Commons</a></li>' for c in cr)
    allsrc = ''.join(f'<li><a href="{E(u)}">{E(t)}</a></li>' for t, u in S.SRC.values())
    body = f'''<section class="pagehead"><div class="wrap"><h1>About this site</h1><p class="lede">Built by West Whiteland residents who volunteer on stormwater, to make flood risk and the township’s stormwater work easy to see and easy to follow.</p></div></section>
<div class="wrap block">
<section class="story"><figure class="wide"><img src="img/cvt.jpg" alt="The paved Chester Valley Trail running past trees and a white fence" loading="lazy"><figcaption>The Chester Valley Trail follows the Great Valley through the township.</figcaption></figure>
<div class="story-tx"><h2 class="h3">Why stormwater, why here</h2>
<p>West Whiteland is at the headwaters: rain that falls here runs into Valley Creek, then the East Branch of the Brandywine at Downingtown, then on to Wilmington. The township grew fast after Exton Square Mall opened in the 1970s, and many neighborhoods and parking lots were built before modern stormwater rules. Add karst geology, where concentrated water can open sinkholes, and heavier rainstorms, and stormwater becomes a township-wide issue.</p>
<p>The township formed a Stormwater Task Force in 2024. This site tracks its work, maps the flood model results and lists the money that could help.</p></div></section>
<section class="block split">
<div class="panel"><h2 class="h3">How this site is kept current</h2><p>Once a day an automated job checks the township’s public Agenda Center for new Task Force agendas and minutes. It follows the site’s robots.txt rules and its requested pause between pages, and records only titles, dates and links — never page text. Projects, funding and the Task Force timeline are updated by hand from public documents.</p></div>
<div class="panel"><h2 class="h3">Corrections</h2><p>If something here is wrong or out of date, the official document always wins. Please <a href="https://github.com/scott-jeffers/exton-stormwater/issues">tell us</a> with a link and we’ll fix it.</p></div>
</section>
<section class="block" id="credits"><h2 class="h3">Sources &amp; credits</h2>
<ul class="plain fine"><li>Flood model: volunteer HEC-RAS 2D rain-on-grid model of the Valley Creek watershed, NOAA Atlas 14 rainfall, USGS 3DEP lidar; see <a href="../Dashboard/">Valley Creek Flood Watch</a> and the <a href="../County/">Chester County Flood Atlas</a>.</li><li>Live data: National Weather Service, Open-Meteo, USGS Water Data, FEMA National Flood Hazard Layer, PennDOT cameras via Windy.</li>{crs}</ul>
<h3 class="h4">Documents cited</h3><ul class="plain fine srclist">{allsrc}</ul></section>
</div>'''
    page('about.html', 'About — West Whiteland Stormwater', 'Who built this site, how it stays current, and every source it uses.', body, 'about.html')

def build_mark():
    open(os.path.join(ROOT, 'img', 'mark.svg'), 'w').write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" rx="7" fill="#12464c"/><path d="M16 5s8 8.5 8 14.2a8 8 0 0 1-16 0C8 13.5 16 5 16 5z" fill="#f1f2ee"/><path d="M11.5 19.6c1.4 1.2 2.9 1.7 4.5 1.7s3.1-.5 4.5-1.7" fill="none" stroke="#e3a72f" stroke-width="2.2" stroke-linecap="round"/></svg>')

def build_css():
    a = open(os.path.join(ROOT, 'assets', 'base.css')).read(); g = open(os.path.join(ROOT, 'assets', 'guides.css')).read()
    st = open(os.path.join(ROOT, 'assets', 'storm.css')).read()
    open(os.path.join(ROOT, 'assets', 'style.css'), 'w').write(a + '\n' + g + '\n' + st)

OLD = ['services.html', 'meetings.html', 'money.html', 'maps.html', 'flooding.html', 'updates.html']
def redirects():
    # old addresses keep working
    to = {'maps.html': 'flood-map.html', 'flooding.html': 'at-home.html', 'meetings.html': 'task-force.html', 'money.html': 'funding.html'}
    for f in OLD:
        t = to.get(f, 'index.html')
        open(os.path.join(ROOT, f), 'w').write(f'<!doctype html><meta charset="utf-8"><title>Moved</title><meta http-equiv="refresh" content="0; url={t}"><link rel="canonical" href="{t}"><p>This page moved to <a href="{t}">{t}</a>.</p>')

if __name__ == '__main__':
    build_css(); build_mark(); build_home(); build_map(); build_numbers(); build_projects(); build_funding(); build_taskforce(); build_athome(); build_about(); redirects()
    print('built', V)
