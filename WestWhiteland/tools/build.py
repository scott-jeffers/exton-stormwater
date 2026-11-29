#!/usr/bin/env python3
"""Builds every page of Open West Whiteland from data/*.json and tools/content.py.
Run after tools/scrape.py (the GitHub Action does both)."""
import datetime as dt, html, json, os, re, sys, importlib.util, collections
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import content as C

E = lambda s: html.escape(str(s), quote=True)
def load(n, d):
    try: return json.load(open(os.path.join(ROOT, 'data', n)))
    except Exception: return d

MEET = load('meetings.json', [])
CHANGES = load('changes.json', [])
SYNC = load('sync.json', {})
BIDS = load('bids.json', None)
NEWS = load('news.json', None)
GEO = load('places.json', {})
TODAY = dt.date.today()
V = TODAY.strftime('%Y%m%d') + 'a'

NAV = [('services.html', 'Services'), ('meetings.html', 'Meetings'), ('money.html', 'Money'), ('projects.html', 'Projects'),
       ('maps.html', 'Maps'), ('flooding.html', 'Flooding'), ('about.html', 'About')]
TABS = [('index.html', 'Home', 'home'), ('services.html', 'Services', 'grid'), ('meetings.html', 'Meetings', 'calendar'),
        ('maps.html', 'Maps', 'map'), ('more', 'More', 'more')]

ICONS = {
 'home': '<path d="M3 11l9-7 9 7v9a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z"/>',
 'grid': '<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>',
 'calendar': '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>',
 'map': '<path d="M9 4l-6 2v14l6-2 6 2 6-2V4l-6 2z"/><path d="M9 4v14M15 6v14"/>',
 'more': '<circle cx="5" cy="12" r="1.6"/><circle cx="12" cy="12" r="1.6"/><circle cx="19" cy="12" r="1.6"/>',
 'flag': '<path d="M5 21V4M5 4h11l-2 4 2 4H5"/>', 'card': '<rect x="3" y="6" width="18" height="13" rx="2"/><path d="M3 10h18M7 15h4"/>',
 'bin': '<path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13"/>', 'doc': '<path d="M7 3h7l5 5v13H7z"/><path d="M14 3v5h5M10 13h6M10 17h6"/>',
 'bell': '<path d="M6 16V11a6 6 0 0 1 12 0v5l2 2H4z"/><path d="M10 21h4"/>', 'tree': '<path d="M12 3l6 9h-4l4 6H6l4-6H6z"/><path d="M12 18v3"/>',
 'folder': '<path d="M3 6h6l2 2h10v11H3z"/>', 'search': '<circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/>',
 'arrow': '<path d="M5 12h14M13 6l6 6-6 6"/>', 'ext': '<path d="M14 4h6v6M20 4l-9 9M18 14v6H4V6h6"/>',
}
def icon(n, cls='ic'):
    return f'<svg class="{cls}" viewBox="0 0 24 24" aria-hidden="true">{ICONS[n]}</svg>'

def money(n, short=True):
    if short and abs(n) >= 1e6: return f'${n/1e6:.1f}M'
    if short and abs(n) >= 1e4: return f'${n/1e3:.0f}K'
    return f'${n:,.0f}'

def page(fn, title, desc, body, active=None, extra_head='', scripts=''):
    nav = ''.join(f'<a href="{h}"{" aria-current=page" if h == active else ""}>{t}</a>' for h, t in NAV)
    tabs = ''.join(
        (f'<button type="button" class="tab" id="moreBtn" aria-expanded="false" aria-controls="moreSheet">{icon(i)}<span>{t}</span></button>' if h == 'more'
         else f'<a class="tab" href="{h}"{" aria-current=page" if h == (active or "index.html") else ""}>{icon(i)}<span>{t}</span></a>') for h, t, i in TABS)
    more = ''.join(f'<a href="{h}">{t}</a>' for h, t in NAV if h not in [x[0] for x in TABS]) + '<a href="updates.html">Township site updates</a>'
    sync = SYNC.get('checked', '')
    doc = f'''<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{E(title)}</title><meta name="description" content="{E(desc)}">
<meta name="theme-color" content="#12464c"><link rel="icon" href="img/mark.svg">
<meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}"><meta property="og:image" content="img/exton-station.jpg">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500..800&family=Public+Sans:ital,wght@0,400;0,500;0,600;0,700;1,400&display=swap" rel="stylesheet">
{extra_head}<link rel="stylesheet" href="assets/style.css?v={V}">
</head><body>
<a class="skip" href="#main">Skip to content</a>
<div class="unofficial" role="note">Independent, resident-built guide. <b>Not the official township website</b> — that’s <a href="https://www.westwhiteland.org">westwhiteland.org</a>.</div>
<header class="top"><div class="top-in">
<a class="brand" href="index.html" aria-label="Open West Whiteland, home"><svg class="mark" viewBox="0 0 32 32" aria-hidden="true"><rect x="13" y="2" width="6" height="28" rx="1"/><rect x="2" y="13" width="28" height="6" rx="1"/><circle cx="16" cy="16" r="4.5" class="dot"/></svg><span>Open<b>West Whiteland</b></span></a>
<nav class="nav" aria-label="Main">{nav}</nav>
</div></header>
<main id="main">{body}</main>
<footer class="foot"><div class="wrap foot-in">
<div><p class="foot-brand">Open West Whiteland</p>
<p>An independent, volunteer-built window into West Whiteland Township, Chester County, Pennsylvania. Built by residents so that everything the township does is easy to find, read and follow.</p>
<p><b>This is not the official township website.</b> For official business, forms and notices, use <a href="https://www.westwhiteland.org">westwhiteland.org</a> or call 610-363-9525. Township pages are linked, not copied; numbers are summarized from public records and cite their source.</p></div>
<div><p class="foot-h">Find</p><a href="services.html">Services</a><a href="meetings.html">Meetings</a><a href="money.html">Budget &amp; money</a><a href="projects.html">Projects</a><a href="maps.html">Maps</a></div>
<div><p class="foot-h">Learn</p><a href="flooding.html">Flooding &amp; stormwater</a><a href="about.html">About West Whiteland</a><a href="updates.html">Township site updates</a><a href="about.html#credits">Sources &amp; credits</a></div>
<p class="foot-meta">Last synced with westwhiteland.org: <span>{E(sync or "not yet — first sync pending")}</span> · <a href="https://github.com/scott-jeffers/exton-stormwater/tree/main/WestWhiteland">Source code</a></p>
</div></footer>
<nav class="tabs" aria-label="Quick">{tabs}</nav>
<div class="sheet" id="moreSheet" hidden><div class="sheet-in"><p class="sheet-h">More</p>{more}</div></div>
{scripts}<script src="assets/app.js?v={V}"></script>
</body></html>'''
    open(os.path.join(ROOT, fn), 'w').write(doc)

# ------------------------------------------------------------------ meetings helpers
def meetings_grouped():
    g = collections.OrderedDict()
    for m in MEET:
        k = (m['date'], m['body'])
        g.setdefault(k, {'date': m['date'], 'body': m['body'], 'items': [], 'minutes': None, 'posted': None})
        e = g[k]; e['items'].append(m)
        if m.get('minutes'): e['minutes'] = m['minutes']
        if m.get('posted') and (not e['posted'] or m['posted'] < e['posted']): e['posted'] = m['posted']
    return list(g.values())

def fmt_date(iso, wd=True):
    d = dt.date.fromisoformat(iso)
    return d.strftime(('%a, ' if wd else '') + '%b ') + str(d.day) + d.strftime(', %Y')

BODY_SHORT = {'Board of Supervisors': 'Supervisors', 'Planning Commission': 'Planning', 'Zoning Hearing Board': 'Zoning Hearing',
              'Historical Commission': 'Historical', 'Public Services Commission': 'Public Services', 'Stormwater Task Force': 'Stormwater',
              'Comprehensive Plan Task Force': 'Comp Plan', 'Pension Advisory Board': 'Pension', 'Board of Auditors': 'Auditors'}

def scorecard():
    G = meetings_grouped(); out = []
    cutoff = (TODAY - dt.timedelta(days=60)).isoformat()
    by = collections.defaultdict(list)
    for m in G: by[m['body']].append(m)
    for body, ms in sorted(by.items(), key=lambda x: -len(x[1])):
        past = [m for m in ms if m['date'] < cutoff]
        withmin = sum(1 for m in past if m['minutes'])
        leads = sorted((dt.date.fromisoformat(m['date']) - dt.date.fromisoformat(m['posted'])).days for m in ms if m['posted'] and m['posted'] <= m['date'])
        out.append({'body': body, 'n': len(ms), 'past': len(past), 'minutes': withmin,
                    'lead': leads[len(leads) // 2] if leads else None})
    return out

# ------------------------------------------------------------------ pages
def build_home():
    G = meetings_grouped()
    up = sorted([m for m in G if m['date'] >= TODAY.isoformat()], key=lambda m: m['date'])[:4]
    recent = sorted([m for m in G if m['date'] < TODAY.isoformat()], key=lambda m: m['date'], reverse=True)[:4]
    def mrow(m):
        main = m['items'][0]
        return (f'<li><a href="{E(main["agenda"] or "meetings.html")}"><time datetime="{m["date"]}"><b>{dt.date.fromisoformat(m["date"]).strftime("%b")}</b>'
                f'{dt.date.fromisoformat(m["date"]).day}</time><span><b>{E(m["body"])}</b><small>{len(m["items"])} document{"s" if len(m["items"]) != 1 else ""} posted'
                f'{" · minutes posted" if m["minutes"] else ""}</small></span></a></li>')
    tasks = ''.join(f'<a class="task" href="{E(h)}">{icon(i)}<span><b>{E(t)}</b><small>{E(s)}</small></span></a>' for t, s, h, i in C.TOP_TASKS)
    ch = list(reversed(CHANGES))[:5]
    chg = ''.join(f'<li><span class="k">{E(c["kind"])}</span> <a href="{E(c.get("url") or "#")}">{E(c["title"])}</a> <time>{E(c["when"][:10])}</time></li>' for c in ch) \
        or '<li class="muted">Tracking began November 2026. New agendas, minutes, bids and page changes on westwhiteland.org will appear here automatically.</li>'
    top_dev = C.DEV[:3]
    devs = ''.join(f'<li><a href="projects.html#dev"><b>{E(d[0])}</b><span>{E(d[2])}</span></a></li>' for d in top_dev)
    gf = C.GF_TOTALS
    body = f'''
<section class="hero"><div class="wrap hero-in">
 <div class="hero-copy">
  <p class="eyebrow">West Whiteland Township · Exton, Chester County</p>
  <h1>Our township, out in the open.</h1>
  <p class="lede">Services, meetings, money, projects and flood maps for the Crossroads of Chester County — in plain language, on any phone, and kept in step with the township’s own website.</p>
  <form class="ask" action="services.html" role="search"><label class="sr" for="q">What do you need?</label>{icon("search")}
   <input id="q" name="q" type="search" placeholder="Try “trash bags”, “deck permit”, “pay sewer bill”" autocomplete="off"><button type="submit">Find</button></form>
 </div>
 <div class="now" id="now" aria-live="polite">
  <div class="now-head"><p>Right now</p><time id="nowTime"></time></div>
  <div class="now-wx" id="wx"><span class="muted">Loading weather…</span></div>
  <div class="now-alert" id="alerts" hidden></div>
  <dl class="now-grid">
   <div><dt>Next public meeting</dt><dd id="nextMeet">{(BODY_SHORT.get(up[0]["body"], up[0]["body"]) + " · " + fmt_date(up[0]["date"], True)) if up else "See the calendar"}</dd></div>
   <div><dt>East Branch Brandywine below Downingtown</dt><dd id="river">—</dd></div>
  </dl>
  <a class="now-link" href="#cams">Live traffic cameras {icon("arrow")}</a>
 </div>
</div></section>

<section class="wrap block"><h2 class="h2">Do it now</h2><div class="tasks">{tasks}</div></section>

<section class="wrap block split">
 <div class="panel"><div class="panel-h"><h2 class="h3">Coming up</h2><a href="meetings.html">All meetings</a></div>
  <ul class="meet">{"".join(mrow(m) for m in up) or "<li class=muted>No upcoming agendas posted yet. Agendas usually appear about five days before a meeting.</li>"}</ul>
  <div class="panel-h sub"><h3 class="h4">Recently</h3></div><ul class="meet">{"".join(mrow(m) for m in recent)}</ul></div>
 <div class="panel"><div class="panel-h"><h2 class="h3">What changed on the township site</h2><a href="updates.html">All updates</a></div>
  <ul class="changes">{chg}</ul>
  <p class="fine">We check westwhiteland.org every day and list new agendas, minutes, bids and page updates here, with a link to the official page.</p></div>
</section>

<section class="money-strip"><div class="wrap ms-in">
 <div><p class="eyebrow light">2026 general fund</p><p class="big-num">{money(gf["revenue_2026"])}</p><p>Most of it comes from the earned income tax — about half of every dollar. Police are the biggest cost.</p><a class="btn btn-gold" href="money.html">Follow the money</a></div>
 <div class="bars" aria-label="2026 general fund revenue by source">{"".join(f'<div class="bar"><span style="--w:{r[3]/gf["revenue_2026"]*100:.1f}%"></span><b>{E(r[0])}</b><i>{money(r[3])}</i></div>' for r in C.GF_REVENUE[:5])}</div>
</div></section>

<section class="wrap block split">
 <div class="panel"><div class="panel-h"><h2 class="h3">Big decisions in motion</h2><a href="projects.html">Project tracker</a></div><ul class="devlist">{devs}</ul></div>
 <div class="panel flood-card"><div class="panel-h"><h2 class="h3">Where water goes in a storm</h2><a href="flooding.html">Flooding</a></div>
  <p>A volunteer flood model of the Valley Creek watershed shows <b>574 West Whiteland buildings</b> touched by water in a 100-year storm and 187 in a 10-year storm. See your street, and what you can do at home.</p>
  <a class="btn" href="maps.html#flood">Open the flood map</a></div>
</section>

<section class="wrap block" id="cams"><div class="panel-h"><h2 class="h2">Live traffic cameras</h2><p class="fine">PennDOT cameras via <a href="https://www.windy.com/webcams">Windy</a>. Images refresh every few minutes; tap one for the full view.</p></div>
 <div class="cams" id="camGrid"><p class="muted">Loading cameras…</p></div></section>

<section class="wrap block pride">
 <figure><img src="img/exton-station.jpg" alt="An Amtrak Keystone train arriving at Exton station under a red-roofed platform canopy" loading="lazy"></figure>
 <div><h2 class="h2">The Crossroads of Chester County</h2>
 <p>Settled by Welsh Quakers on William Penn’s Welsh Tract, split from Whiteland Township in 1765, and grown from about 7,900 people in 1973 to {C.STATS["pop2020"]:,} in 2020. Two highways, two train stations, the Chester Valley Trail and Valley Creek all meet here.</p>
 <a class="btn" href="about.html">About West Whiteland</a></div>
</section>'''
    page('index.html', 'Open West Whiteland — services, meetings, money and maps for West Whiteland Township', 'An independent, resident-built guide to West Whiteland Township (Exton, PA): services, meetings, budget, projects, flood maps and live conditions.', body, 'index.html')

def build_services():
    cats = ''.join(f'<a href="#{k}">{E(n)}</a>' for n, k, _ in C.SERVICES)
    secs = []
    for n, k, items in C.SERVICES:
        lis = ''.join(f'<li data-k="{E((t + " " + d + " " + kw).lower())}"><a href="{E(h)}"><b>{E(t)}</b><span>{E(d)}</span>{icon("ext", "ext") if h.startswith("http") else ""}</a></li>' for t, d, h, kw in items)
        secs.append(f'<section class="svc" id="{k}"><h2 class="h3">{E(n)}</h2><ul>{lis}</ul></section>')
    body = f'''<section class="pagehead"><div class="wrap"><h1>How do I…</h1><p class="lede">The things residents most often need from the township, in plain words. Each one opens the official page or form.</p>
<form class="ask big" role="search" onsubmit="return false"><label class="sr" for="sq">Search services</label>{icon("search")}<input id="sq" type="search" placeholder="Search: leaves, deck, sewer, dog, records…" autocomplete="off"></form>
<nav class="chips" aria-label="Categories">{cats}</nav></div></section>
<div class="wrap svcs" id="svcs">{"".join(secs)}<p class="empty" id="svcEmpty" hidden>Nothing matched. Try a simpler word, or call the township at <a href="tel:6103639525">610-363-9525</a> (weekdays 8–5).</p></div>
<section class="wrap block contact"><div class="panel"><h2 class="h3">Still stuck?</h2><p>West Whiteland Township Building, 101 Commerce Drive, Exton, PA 19341 · <a href="tel:6103639525">610-363-9525</a> · Monday–Friday, 8 a.m.–5 p.m. In an emergency, call 911.</p></div></section>'''
    page('services.html', 'How do I… — Open West Whiteland', 'Find West Whiteland Township services: trash, permits, bills, parks, records and more.', body, 'services.html')

def build_meetings():
    G = meetings_grouped()
    bodies = sorted({m['body'] for m in G}, key=lambda b: -sum(1 for m in G if m['body'] == b))
    chips = '<button type="button" class="chip" aria-pressed="true" data-b="">All</button>' + ''.join(f'<button type="button" class="chip" aria-pressed="false" data-b="{E(b)}">{E(BODY_SHORT.get(b, b))}</button>' for b in bodies)
    rows = []
    for m in sorted(G, key=lambda m: m['date'], reverse=True):
        docs = ''.join(f'<a href="{E(i["agenda"])}">{E(i["title"])}</a>' for i in m['items'] if i.get('agenda'))
        mins = f'<a class="mins" href="{E(m["minutes"])}">Minutes</a>' if m['minutes'] else ('<span class="mins none">Minutes not yet posted</span>' if m['date'] < (TODAY - dt.timedelta(days=45)).isoformat() else '<span class="mins later">Minutes come later</span>')
        fut = ' future' if m['date'] >= TODAY.isoformat() else ''
        rows.append(f'<li class="mrow{fut}" data-b="{E(m["body"])}" data-y="{m["date"][:4]}"><time datetime="{m["date"]}">{fmt_date(m["date"])}</time><div><p class="mb">{E(m["body"])}</p><div class="docs">{docs}</div></div>{mins}</li>')
    sc = scorecard()
    scr = ''.join(f'<tr><th scope="row">{E(s["body"])}</th><td>{s["n"]}</td><td>{s["minutes"]} of {s["past"]}' + (f' <span class="pct">{s["minutes"]/s["past"]*100:.0f}%</span>' if s["past"] else '') + f'</td><td>{s["lead"] if s["lead"] is not None else "—"} days</td></tr>' for s in sc)
    years = sorted({m['date'][:4] for m in G}, reverse=True)
    body = f'''<section class="pagehead"><div class="wrap"><h1>Meetings</h1><p class="lede">Every agenda and set of minutes the township has posted for its boards and commissions, newest first. Meetings are open to the public; most are hybrid, so you can join in person at the Township Building or on Zoom.</p></div></section>
<div class="wrap block">
<div class="how-grid">
 <div class="panel"><h2 class="h4">Who decides what</h2><ul class="plain"><li><b>Board of Supervisors</b> — the elected governing body. Adopts the budget, ordinances and final plan approvals.</li><li><b>Planning Commission</b> — reviews development plans and recommends to the Supervisors.</li><li><b>Zoning Hearing Board</b> — hears variance requests and zoning challenges.</li><li><b>Historical Commission</b> — advises on projects near historic resources.</li><li><b>Stormwater Task Force</b> — works on the township’s stormwater issues.</li></ul></div>
 <div class="panel"><h2 class="h4">How to take part</h2><ol class="plain num"><li>Find the agenda below — it’s usually posted about five days ahead.</li><li>Go to the Township Building, 101 Commerce Dr., or use the Zoom link printed on the agenda.</li><li>Speak during public comment, or email comments to the township beforehand.</li><li>Missed it? Watch the <a href="https://www.westwhiteland.org/482/Recorded-Board-and-Commission-Meetings">recordings</a>.</li></ol></div>
</div>
<div class="filters"><div class="chips" role="group" aria-label="Filter by board">{chips}</div>
<label class="yr">Year <select id="yr"><option value="">All years</option>{"".join(f"<option{' selected' if y == str(TODAY.year) else ''}>{y}</option>" for y in years)}</select></label></div>
<ul class="mlist" id="mlist">{"".join(rows)}</ul>
<section class="block" id="score"><h2 class="h3">Openness check</h2><p class="sub">Computed from the township’s Agenda Center. “Lead time” is the median number of days between an agenda being posted and the meeting. Minutes are counted for meetings more than 60 days ago.</p>
<div class="tablewrap"><table class="score"><thead><tr><th scope="col">Board</th><th scope="col">Meetings listed</th><th scope="col">Minutes posted</th><th scope="col">Agenda lead time</th></tr></thead><tbody>{scr}</tbody></table></div>
<p class="fine">Some bodies (for example the Zoning Hearing Board and task forces) may keep minutes in other places, or adopt them months later; a missing link here means it isn’t in the Agenda Center yet, not that minutes don’t exist. Source: <a href="https://www.westwhiteland.org/AgendaCenter">westwhiteland.org/AgendaCenter</a>.</p></section>
</div>'''
    page('meetings.html', 'Meetings, agendas & minutes — Open West Whiteland', 'Every West Whiteland Township agenda and set of minutes, searchable by board, with an openness check.', body, 'meetings.html')

def build_money():
    gf = C.GF_TOTALS
    rev = json.dumps([[r[0], r[3]] for r in C.GF_REVENUE]); dep = json.dumps([[d[0], d[3], d[1], d[2]] for d in C.GF_DEPTS])
    drows = ''.join(f'<tr><th scope="row">{E(d[0])}</th><td>{money(d[1], False)}</td><td>{money(d[2], False)}</td><td><b>{money(d[3], False)}</b></td><td class="{"up" if d[3] > d[2] else "down"}">{(d[3]-d[2])/d[2]*100:+.0f}%</td></tr>' for d in C.GF_DEPTS)
    funds = ''.join(f'<li><b>{money(f[1])}</b><span><i>{E(f[0])}</i>{E(f[2])}</span></li>' for f in C.OTHER_FUNDS)
    cats = collections.OrderedDict()
    for p in C.CAPITAL: cats.setdefault(p[1], []).append(p)
    caps = ''.join(f'<section class="capcat"><h3 class="h4">{E(c)} <span>{money(sum(p[2] for p in ps))} across {len(ps)} projects</span></h3><ul>' +
                   ''.join(f'<li><div><b>{E(p[0])}</b><span>{E(p[3])}</span></div><p class="amt">{money(p[2])}</p><p class="st st-{re.sub("[^a-z]", "", p[4].split()[0].lower())}">{E(p[4])}</p></li>' for p in ps) + '</ul></section>' for c, ps in cats.items())
    bids = ''
    if BIDS:
        bids = '<ul class="bidlist">' + ''.join(f'<li><a href="{E(b["url"])}"><b>{E(b["title"])}</b><span>{E(b.get("status", ""))} {E(b.get("closes", ""))}</span></a></li>' for b in BIDS) + '</ul>'
    else:
        bids = '<p>Open bids and requests for proposals are listed on the township’s <a href="https://www.westwhiteland.org/288/Bids-RFPs">Bids &amp; RFPs page</a>. Our daily sync will list each new one here with its closing date as soon as it is posted.</p>'
    grants = sum(1 for p in C.CAPITAL if 'grant' in p[3].lower())
    body = f'''<section class="pagehead"><div class="wrap"><h1>Follow the money</h1><p class="lede">Where West Whiteland’s money comes from, what it pays for, and the projects it’s saving and applying for. Figures are from the township’s <a href="{E(C.BUDGET_SRC[1])}">{E(C.BUDGET_SRC[0])}</a>; the adopted budget can differ slightly.</p></div></section>
<div class="wrap block">
<div class="kpis"><div><p class="big-num">{money(gf["revenue_2026"])}</p><p>2026 general fund revenue</p></div><div><p class="big-num">{money(gf["expense_2026"])}</p><p>operating spending</p></div><div><p class="big-num">{money(gf["transfers_out_2026"])}</p><p>moved to capital &amp; reserve funds</p></div><div><p class="big-num">{C.GF_REVENUE[0][3]/gf["revenue_2026"]*100:.0f}%</p><p>comes from the earned income tax</p></div></div>
<div class="split">
 <div class="panel"><h2 class="h3">Where it comes from</h2><div class="chart"><canvas id="revChart" aria-label="2026 general fund revenue by source" role="img"></canvas></div></div>
 <div class="panel"><h2 class="h3">What it pays for</h2><div class="chart"><canvas id="depChart" aria-label="2026 general fund spending by department" role="img"></canvas></div></div>
</div>
<section class="block"><h2 class="h3">Department by department</h2><div class="tablewrap"><table class="money"><thead><tr><th scope="col">General fund department</th><th scope="col">2024 actual</th><th scope="col">2025 projected</th><th scope="col">2026 budget</th><th scope="col">vs 2025</th></tr></thead><tbody>{drows}</tbody></table></div>
<p class="fine">“Legislative / executive” includes the general fund’s transfers to the Public Service (capital) fund. In 2024 the general fund ended {money(gf["surplus_2024"])} ahead of spending; state and federal (intergovernmental) revenue was unusually high that year — $2.3M, against about $0.8M budgeted in 2025 and 2026.</p></section>
<section class="block"><h2 class="h3">The other funds</h2><p class="sub">Some services are paid for separately, mostly by the fees for that service.</p><ul class="funds">{funds}</ul></section>
<section class="block" id="capital"><h2 class="h3">The capital plan</h2><p class="sub">Roads, trails, parks and planning projects in the township’s 2022–2032 capital plan. {grants} of {len(C.CAPITAL)} depend on grants the township has won, applied for, or is seeking.</p>{caps}</section>
<section class="block" id="bids"><h2 class="h3">Bids &amp; RFPs</h2>{bids}</section>
<section class="block"><h2 class="h3">Go deeper</h2><ul class="plain links"><li><a href="{E(C.BUDGET_SRC[1])}">2026 Preliminary Budget (PDF)</a></li><li><a href="https://www.westwhiteland.org/220/Finance">Finance Department</a></li><li><a href="https://www.westwhiteland.org/490/State-of-the-Township-Reports">State of the Township reports</a></li><li><a href="https://www.westwhiteland.org/181/Taxes">Taxes</a></li><li><a href="https://www.westwhiteland.org/208/Open-Records---Right-to-Know-Requests">Ask for records (Right-to-Know)</a></li></ul></section>
</div>'''
    page('money.html', 'Budget & money — Open West Whiteland', 'West Whiteland Township’s 2026 budget, capital plan and bids, explained.', body, 'money.html',
         scripts=f'<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"></script><script>window.REV={rev};window.DEP={dep};</script>')

def build_projects():
    devs = ''.join(f'<li class="dev" data-kind="{E(d[5])}"><p class="dk">{E(d[5])}</p><h3 class="h4">{E(d[0])}</h3><p>{E(d[1])}</p><p class="dst">{E(d[2])}</p></li>' for d in C.DEV)
    pins = [{'n': d[0], 's': d[2], 'k': d[5], 'p': GEO.get(d[4])} for d in C.DEV if d[4] and GEO.get(d[4])]
    pins += [{'n': p[0], 's': p[4], 'k': 'Capital: ' + p[1], 'p': GEO.get(p[5])} for p in C.CAPITAL if p[5] and GEO.get(p[5])]
    body = f'''<section class="pagehead"><div class="wrap"><h1>Projects</h1><p class="lede">What’s being built, planned and decided in West Whiteland — private development before the Planning Commission and Supervisors, and the township’s own road, trail and park projects.</p></div></section>
<div class="wrap block">
<div class="mapbox small"><div id="pmap" class="map" aria-label="Map of projects"></div></div>
<section class="block" id="dev"><h2 class="h3">Development tracker</h2><p class="sub">From the township’s <a href="{E(C.DEV_SRC[1])}">{E(C.DEV_SRC[0])}</a>, 2026 agendas, and news coverage. Status is as of the most recent public document.</p><ul class="devgrid">{devs}</ul></section>
<section class="block"><h2 class="h3">Transportation</h2><div class="split">
<div class="panel"><h3 class="h4">Route 100 (Pottstown Pike) widening</h3><p>A PennDOT project to add capacity on Route 100 in West Whiteland, now in design. A township study committee also looked at congestion along the corridor near the Exton train station.</p><p><a href="https://www.pa.gov/agencies/penndot/projects-near-you/district-6-projects/route-100-pottstown-pike-widening-project">PennDOT project page</a> · <a href="https://www.westwhiteland.org/291/Route-100-Traffic-Congestion">Township page</a></p></div>
<div class="panel"><h3 class="h4">Chester Valley Trail, Phase IVa</h3><p>Chester County’s trail extension over Whitford Road. Work began Nov. 23, 2026; expect weekday delays on Whitford Rd (7 a.m.–3:30 p.m.) through the end of the year, weather permitting.</p><p><a href="https://www.westwhiteland.org/296/Chester-Valley-Trail-CVT">Township CVT page</a></p></div>
</div></section>
<section class="block"><h2 class="h3">The township’s capital projects</h2><p>Every road, trail and park project in the capital plan, with cost and funding, is on the <a href="money.html#capital">money page</a>.</p></section>
<section class="block"><h2 class="h3">Comprehensive Plan</h2><p>The township is rewriting its long-range plan — how West Whiteland should grow, move and protect what matters. After a 2025 public survey, a task force has been reviewing the draft monthly; adoption was expected in spring or summer 2026. <a href="https://www.westwhiteland.org/216/Comprehensive-Plan">Follow the plan</a> · <a href="meetings.html">Task force agendas</a></p></section>
</div>'''
    page('projects.html', 'Projects & development — Open West Whiteland', 'Track development applications, roads, trails and park projects in West Whiteland Township.', body, 'projects.html',
         extra_head='<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">',
         scripts=f'<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script><script>window.PINS={json.dumps(pins)};</script>')

def build_maps():
    parks = {k: v for k, v in GEO.items() if 'Park' in k and v}
    body = f'''<section class="pagehead"><div class="wrap"><h1>Maps</h1><p class="lede">One map for the whole township: flood depths from the Valley Creek model, FEMA flood zones, parks, train stations, projects and live traffic cameras. Turn layers on and off with the layer button.</p></div></section>
<div class="mapbox full" id="flood"><div id="bigmap" class="map tall" aria-label="Township map"></div>
 <div class="maplegend" id="mlegend"><span><i class="lg lg-d1"></i>0.5–1 ft</span><span><i class="lg lg-d2"></i>1–3 ft</span><span><i class="lg lg-d3"></i>3+ ft</span><span class="fine">Modeled flood depth</span></div></div>
<div class="wrap block split">
 <div class="panel"><h2 class="h4">About the flood layers</h2><p>The 10-year and 100-year layers come from a volunteer HEC-RAS rain-on-grid model of the Valley Creek watershed (1-meter USGS lidar, 2,383 storm pipes, 199 road crossings). They show where water may stand in those storms — a planning tool, not an official flood map. FEMA’s zones are shown for comparison.</p><p><a href="../Dashboard/">Valley Creek Flood Watch</a> · <a href="../County/">Chester County Flood Atlas</a></p></div>
 <div class="panel"><h2 class="h4">More official maps</h2><ul class="plain links"><li><a href="https://ecode360.com/WE2141">Zoning map &amp; code (eCode360)</a></li><li><a href="https://www.westwhiteland.org/499/Map-Gallery">Township map gallery</a></li><li><a href="https://www.westwhiteland.org/248/FEMA-Floodplains">FEMA floodplains</a></li><li><a href="https://msc.fema.gov/portal/home">FEMA Flood Map Service Center</a></li></ul></div>
</div>'''
    page('maps.html', 'Maps — Open West Whiteland', 'Interactive map of West Whiteland: flood model, FEMA zones, parks, projects and traffic cameras.', body, 'maps.html',
         extra_head='<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">',
         scripts=f'<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script><script>window.PARKS={json.dumps(parks)};window.STATIONS={json.dumps({k: GEO[k] for k in ("Exton station", "Whitford station") if GEO.get(k)})};window.PINS={json.dumps([{"n": d[0], "s": d[2], "k": d[5], "p": GEO.get(d[4])} for d in C.DEV if d[4] and GEO.get(d[4])])};</script>')

def build_flooding():
    # homeowner guides, shared with the Morrisville project
    gpath = os.path.join(ROOT, 'tools', 'guides.py')
    spec = importlib.util.spec_from_file_location('guides', gpath); g = importlib.util.module_from_spec(spec); spec.loader.exec_module(g)
    for x in g.G: x['done'] = None
    gh = g.build().replace('<!-- GUIDES:START -->', '').replace('<h2>Five fixes, from free to a weekend project</h2>', '<h2 class="h2">Five fixes at home, from free to a weekend project</h2>')
    gh = re.sub(r'report it to the borough instead', 'report it to the township instead', gh)
    gh = gh.replace('or near the levee', 'or right next to a creek').replace('Morrisville yards', 'West Whiteland yards').replace('Chapter 370', 'Chapter 270, Stormwater Management').replace('the borough', 'the township')
    sw = [m for m in meetings_grouped() if m['body'] == 'Stormwater Task Force']
    swl = ''.join(f'<li><a href="{E(m["items"][0]["agenda"])}">{fmt_date(m["date"])}</a>{" · <a href=" + chr(34) + E(m["minutes"]) + chr(34) + ">minutes</a>" if m["minutes"] else ""}</li>' for m in sw[:6])
    body = f'''<section class="pagehead flood-head"><div class="wrap"><h1>Flooding &amp; stormwater</h1><p class="lede">West Whiteland sits at the top of the Valley Creek watershed, on carbonate (karst) rock, with a lot of pavement. That combination makes stormwater a township-wide issue — and a lot of it starts on our own roofs and driveways.</p></div></section>
<div class="wrap block">
<div class="kpis"><div><p class="big-num">574</p><p>West Whiteland buildings touched by water in the modeled 100-year storm</p></div><div><p class="big-num">187</p><p>in the modeled 10-year, 6-hour storm</p></div><div><p class="big-num">2023</p><p>year the township adopted its current stormwater ordinance (Ch. 270)</p></div></div>
<div class="split">
 <div class="panel"><h2 class="h3">What the township is doing</h2><ul class="plain"><li>A <b>Stormwater Task Force</b> meets regularly — agendas and minutes below.</li><li>A <b>stormwater management ordinance</b> (Chapter 270, adopted April 2023) sets the rules for new development and grading.</li><li>A <b>stormwater / grading permit</b> is required when you move earth or add hard surfaces.</li><li>As an MS4 community, the township reports to the state on keeping pollution out of storm drains.</li></ul>
 <p><a href="https://www.westwhiteland.org/179/Stormwater-Management">Township stormwater page</a> · <a href="https://ecode360.com/WE2141">Read Chapter 270</a> · <a href="https://www.westwhiteland.org/502/StormwaterGrading-Permit-Application">Grading permit</a></p></div>
 <div class="panel"><h2 class="h3">Stormwater Task Force meetings</h2><ul class="plain">{swl or "<li>None listed yet.</li>"}</ul><p><a href="meetings.html">All meetings</a></p></div>
</div>
<div class="split block">
 <div class="panel"><h2 class="h3">See your street</h2><p>Open the township map with the 10-year and 100-year flood layers from the volunteer Valley Creek model, or the full Valley Creek Flood Watch with live rain and storm-matched maps.</p><p><a class="btn" href="maps.html#flood">Township flood map</a> <a class="btn btn-ghost" href="../Dashboard/">Valley Creek Flood Watch</a></p></div>
 <div class="panel warn"><h2 class="h3">When water rises</h2><ul class="plain"><li><b>Turn around, don’t drown.</b> Six inches of moving water can knock you down; twelve can float a car.</li><li>Sign up for <a href="https://www.westwhiteland.org/294/Code-Red">Code Red alerts</a>.</li><li>Never enter a flooded basement until the power is off.</li><li>Homeowners insurance doesn’t cover floods, and flood policies usually take 30 days to start.</li></ul></div>
</div>
</div>
<div class="guides-wrap">{gh}</div>'''
    page('flooding.html', 'Flooding & stormwater — Open West Whiteland', 'Valley Creek flood maps, what the township is doing about stormwater, and step-by-step fixes for homeowners.', body, 'flooding.html')

def build_about():
    cr = load('../img/credits.json', [])
    try: cr = json.load(open(os.path.join(ROOT, 'img', 'credits.json')))
    except Exception: cr = []
    crs = ''.join(f'<li>{E(c["title"])} — {E(c["author"])}, <a href="{E(c["licurl"] or c["source"])}">{E(c["license"])}</a>, via <a href="{E(c["source"])}">Wikimedia Commons</a></li>' for c in cr)
    body = f'''<section class="pagehead"><div class="wrap"><h1>About West Whiteland</h1><p class="lede">“Pride in Our Past. Pride in Our Progress.” — the township’s motto, and a fair description of a place that has been a farm valley, a crossroads village, a mall town and now a growing suburb with two train stations.</p></div></section>
<div class="wrap block">
<div class="kpis"><div><p class="big-num">{C.STATS["pop2020"]:,}</p><p>people at the 2020 census</p></div><div><p class="big-num">{C.STATS["area"]}</p><p>square miles</p></div><div><p class="big-num">1765</p><p>West Whiteland split from Whiteland Township</p></div><div><p class="big-num">2</p><p>train stations: Exton and Whitford</p></div></div>
<section class="story"><figure class="wide"><img src="img/thomas-mill.jpg" alt="Thomas Mill, a stone and red-painted mill building on the National Register" loading="lazy"><figcaption>Thomas Mill, on the National Register of Historic Places.</figcaption></figure>
<div class="story-tx"><h2 class="h3">From the Welsh Tract to the Crossroads</h2>
<p>In 1684 William Penn sold more than 40,000 acres to Welsh Quakers; Whiteland was its western edge, formed as a township in 1704 and divided into East and West in 1765. The name may come from the Welsh village of Whitland — or from the fog that fills the Great Valley and turns the land white.</p>
<p>For two centuries this was farmland and stone mills. Then came the Lincoln Highway (Route 30) and Route 100, meeting at the crossroads village of Exton. When Exton Square Mall opened in the 1970s, the township grew from about 7,900 people to more than 16,000 by 2000, and started its own police department to keep up.</p>
<p>Today the questions are about what comes next: the future of the mall site, traffic on Route 100, trails, parks, stormwater and protecting more than fifty historic sites.</p></div></section>
<div class="gallery"><figure><img src="img/guernsey-cow.jpg" alt="Vintage postcard of the Guernsey Cow restaurant on the Lincoln Highway with its giant cow sign" loading="lazy"><figcaption>The Guernsey Cow on the Lincoln Highway, a mid-century landmark.</figcaption></figure><figure><img src="img/ivy-cottage.jpg" alt="Ivy Cottage, a stone house with gables and a wrap-around porch" loading="lazy"><figcaption>Ivy Cottage, preserved along Route 30.</figcaption></figure><figure><img src="img/millers-house.jpg" alt="A three-story stone miller's house with red shutters" loading="lazy"><figcaption>The Miller’s House.</figcaption></figure><figure><img src="img/cvt.jpg" alt="The paved Chester Valley Trail running past trees and a white fence" loading="lazy"><figcaption>The Chester Valley Trail.</figcaption></figure></div>
<section class="block split">
<div class="panel"><h2 class="h3">How the township works</h2><p>West Whiteland is a Pennsylvania township of the second class. Residents elect a <b>Board of Supervisors</b>, which hires a Township Manager to run day-to-day operations: police, public works (roads, sewer, stormwater, parks), codes and permits, planning and zoning, and finance. Appointed boards — the Planning Commission, Zoning Hearing Board, Historical Commission and others — advise and decide specific questions in public meetings.</p><p><a href="https://www.westwhiteland.org/165/Board-of-Supervisors">Board of Supervisors</a> · <a href="https://www.westwhiteland.org/429/Staff-Directory">Staff directory</a></p></div>
<div class="panel"><h2 class="h3">Why this site exists</h2><p>Good government is easier to support when it’s easy to see. This site gathers what the township already publishes — agendas, minutes, budgets, plans — and makes it readable on a phone, adds maps and live conditions, and checks the official site every day for anything new.</p><p>It’s independent and volunteer-built. If something here is wrong or out of date, the official page always wins; please <a href="https://github.com/scott-jeffers/exton-stormwater/issues">tell us</a>.</p></div>
</section>
<section class="block" id="credits"><h2 class="h3">Sources &amp; credits</h2><ul class="plain fine"><li>West Whiteland Township: Agenda Center, 2026 Preliminary Budget, 2025 Planning &amp; Zoning Annual Report, “History of Whiteland and Exton” — all at westwhiteland.org, linked throughout.</li><li>U.S. Census Bureau (2020 census; TIGER boundary), FEMA National Flood Hazard Layer, USGS water data, National Weather Service, Open-Meteo, PennDOT cameras via Windy.</li><li>Flood model: volunteer HEC-RAS model of Valley Creek (see the Chester County Flood Atlas).</li><li>News: MyChesCo, Bisnow, PhillyVoice coverage of the Exton Square redevelopment.</li>{crs}</ul></section>
</div>'''
    page('about.html', 'About West Whiteland — Open West Whiteland', 'History, numbers and how government works in West Whiteland Township, Chester County, PA.', body, 'about.html')

def build_updates():
    rows = ''.join(f'<li><time>{E(c["when"][:10])}</time><span class="k">{E(c["kind"])}</span><a href="{E(c.get("url") or "#")}">{E(c["title"])}</a></li>' for c in reversed(CHANGES[-300:]))
    s = SYNC
    body = f'''<section class="pagehead"><div class="wrap"><h1>Township site updates</h1><p class="lede">A running log of what changes on westwhiteland.org — new agendas, minutes, bids, and edits to township pages — so nothing slips by.</p></div></section>
<div class="wrap block"><div class="panel sync"><h2 class="h4">Sync status</h2><p>Last check: <b>{E(s.get("checked") or "first sync pending")}</b>{(" · " + str(s.get("pages")) + " pages, " + str(s.get("meetings")) + " agenda items tracked") if s.get("pages") else ""}.</p>
<p class="fine">How it works: once a day an automated job reads the township’s public site, politely — it follows the site’s robots.txt rules and its requested 10-second pause between pages — and records titles, dates and links. It does not copy page text; it links to the official page.</p></div>
<ul class="loglist">{rows or "<li class=muted>Nothing logged yet. The first daily sync will set the starting point; changes after that appear here.</li>"}</ul></div>'''
    page('updates.html', 'Township site updates — Open West Whiteland', 'A log of changes on the West Whiteland Township website.', body, 'updates.html')

def build_mark():
    open(os.path.join(ROOT, 'img', 'mark.svg'), 'w').write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" rx="7" fill="#12464c"/><rect x="13" y="4" width="6" height="24" rx="1" fill="#f1f2ee"/><rect x="4" y="13" width="24" height="6" rx="1" fill="#f1f2ee"/><circle cx="16" cy="16" r="4.5" fill="#e3a72f"/></svg>')

def build_css():
    a = open(os.path.join(ROOT, 'assets', 'base.css')).read(); g = open(os.path.join(ROOT, 'assets', 'guides.css')).read()
    open(os.path.join(ROOT, 'assets', 'style.css'), 'w').write(a + '\n' + g)

if __name__ == '__main__':
    build_css(); build_mark(); build_home(); build_services(); build_meetings(); build_money(); build_projects(); build_maps(); build_flooding(); build_about(); build_updates()
    print('built', V)
