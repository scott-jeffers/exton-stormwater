#!/usr/bin/env python3
"""Keeps Open West Whiteland in sync with the township's official website.

What it does, politely:
  * reads robots.txt and obeys it for our user agent, including Crawl-delay
  * crawls the township's content pages (from its own /sitemap), the Agenda
    Center (agendas + minutes, by year), and - only where robots.txt allows
    our user agent - Bids & RFPs, News Flash and the Calendar
  * writes clean JSON to ../data/ and a change log of what moved since last run

Usage:
  python3 tools/scrape.py                 # live crawl (used by the GitHub Action)
  python3 tools/scrape.py --cache DIR     # also save raw HTML to DIR
  python3 tools/scrape.py --from-cache DIR  # parse previously saved HTML only

What it keeps: facts and links only - page titles and addresses, meeting dates,
agenda/minutes links, bid titles and closing dates - plus a fingerprint of each page
so changes can be flagged. The township's Terms of Use don't permit copying its
content, so page text is never stored or republished; readers are sent to the
official page. The official site is always the source of record.
"""
import argparse, datetime as dt, hashlib, html, json, os, re, sys, time, urllib.parse, urllib.request, urllib.robotparser
from html.parser import HTMLParser

BASE = 'https://www.westwhiteland.org'
UA = 'OpenWestWhitelandBot/1.0 (+https://github.com/scott-jeffers/exton-stormwater; volunteer civic mirror)'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'data')
NOW = dt.datetime.now(dt.timezone.utc)

# ---------------------------------------------------------------- fetching
class Fetcher:
    def __init__(self, cache=None, from_cache=None, ua=UA):
        self.ua, self.cache, self.from_cache = ua, cache, from_cache
        self.rp = urllib.robotparser.RobotFileParser()
        self.last = 0.0
        self.count = 0
        if from_cache:
            txt = open(os.path.join(from_cache, '_robots.txt')).read() if os.path.exists(os.path.join(from_cache, '_robots.txt')) else ''
        else:
            txt = self._get(BASE + '/robots.txt', polite=False) or ''
            if cache:
                os.makedirs(cache, exist_ok=True); open(os.path.join(cache, '_robots.txt'), 'w').write(txt)
        self.rp.parse(txt.splitlines())
        self.delay = max(10.0, float(self.rp.crawl_delay(self.ua) or self.rp.crawl_delay('*') or 10))

    def allowed(self, url):
        return self.rp.can_fetch(self.ua, url)

    def _key(self, url):
        return hashlib.md5(url.encode()).hexdigest()[:16] + '.html'

    def _get(self, url, polite=True):
        if polite:
            wait = self.last + self.delay - time.time()
            if wait > 0: time.sleep(wait)
        req = urllib.request.Request(url, headers={'User-Agent': self.ua, 'Accept': 'text/html,application/xhtml+xml'})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                body = r.read().decode('utf-8', 'replace')
                final = r.geturl()
        except Exception as e:
            print('  !', url, e, file=sys.stderr); body, final = None, url
        self.last = time.time(); self.count += 1
        return body if not polite else (body, final)

    def get(self, path):
        url = path if path.startswith('http') else BASE + path
        if self.from_cache:
            f = os.path.join(self.from_cache, self._key(url))
            if os.path.exists(f):
                d = json.load(open(f)); return d['body'], d['final']
            return None, url
        if not self.allowed(url):
            print('  robots.txt disallows', url); return None, url
        body, final = self._get(url)
        if self.cache and body:
            json.dump({'url': url, 'final': final, 'body': body}, open(os.path.join(self.cache, self._key(url)), 'w'))
        print(f'  [{self.count}] {path}')
        return body, final

# ---------------------------------------------------------------- html helpers
KEEP = {'h2', 'h3', 'h4', 'p', 'ul', 'ol', 'li', 'a', 'strong', 'b', 'em', 'i', 'table', 'thead', 'tbody', 'tr', 'td', 'th', 'br', 'blockquote'}
DROP = {'script', 'style', 'noscript', 'iframe', 'form', 'button', 'select', 'svg', 'input', 'nav'}

class Clean(HTMLParser):
    """Turns CivicPlus markup into small, safe HTML: headings, paragraphs, lists, tables, links."""
    def __init__(self):
        super().__init__(convert_charrefs=True); self.out = []; self.skip = 0; self.links = []
    def handle_starttag(self, tag, attrs):
        if tag in DROP: self.skip += 1; return
        if self.skip: return
        if tag == 'h1': tag = 'h2'
        if tag in ('h5', 'h6'): tag = 'h4'
        if tag == 'div': self.out.append('\n'); return
        if tag not in KEEP: return
        if tag == 'a':
            href = dict(attrs).get('href') or ''
            if not href or href.startswith(('javascript:', '#')): self.out.append('<a>'); return
            href = urllib.parse.urljoin(BASE + '/', href)
            self.links.append(href)
            self.out.append(f'<a href="{html.escape(href, quote=True)}" rel="noopener">'); return
        self.out.append(f'<{tag}>')
    def handle_endtag(self, tag):
        if tag in DROP: self.skip = max(0, self.skip - 1); return
        if self.skip: return
        if tag == 'h1': tag = 'h2'
        if tag in ('h5', 'h6'): tag = 'h4'
        if tag in KEEP and tag != 'br': self.out.append(f'</{tag}>')
    def handle_data(self, d):
        if not self.skip: self.out.append(html.escape(d, quote=False))
    def result(self):
        h = ''.join(self.out)
        h = re.sub(r'<a>(.*?)</a>', r'\1', h, flags=re.S)
        h = re.sub(r'<(p|li|h2|h3|h4|strong|b|em|td)>\s*</\1>', '', h)
        h = re.sub(r'[ \t\r\f\v]+', ' ', h)
        h = re.sub(r'\n\s*\n+', '\n', h).strip()
        # stray text outside block tags becomes paragraphs
        lines = []
        for ln in h.split('\n'):
            ln = ln.strip()
            if not ln: continue
            if not re.match(r'^<(h\d|p|ul|ol|li|table|thead|tbody|tr|td|th|/|blockquote)', ln): ln = f'<p>{ln}</p>'
            lines.append(ln)
        return '\n'.join(lines)

def text_of(h):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h or ''))).strip()

def slugify(s):
    return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')[:60] or 'page'

# ---------------------------------------------------------------- page parsing
def parse_page(body, path):
    pid = re.search(r'id="hdnPageID"[^>]*value="(\d+)"', body)
    parent = re.search(r'id="hdnParentID"[^>]*value="(\d*)"', body)
    title = re.search(r'id="pageMenuTitle"[^>]*value="([^"]*)"', body)
    crumbs = [text_of(c) for c in re.findall(r'<li[^>]*>\s*<a[^>]*class="breadCrumb"[^>]*>(.*?)</a>', body, re.S)]
    a = body.find('id="moduleContent"')
    b = min([x for x in (body.find('<!-- GBs', a), body.find('<!-- Footer', a)) if x > 0] or [len(body)])
    seg = body[a:b]
    seg = re.sub(r'^[^>]*>', '', seg, count=1)
    p = Clean(); p.feed(seg); h = p.result()
    t = html.unescape(title.group(1)) if title else (crumbs[-1] if crumbs else path)
    # drop a leading heading that only repeats the title
    h = re.sub(r'^<h2>\s*' + re.escape(html.escape(t, quote=False)) + r'\s*</h2>\n?', '', h)
    h = re.sub(r'^(<p>\s*\d\s*</p>\n?)+', '', h)  # CivicPlus "9 1 1 2" artifacts
    docs = sorted({l for l in p.links if '/DocumentCenter/' in l or l.lower().endswith('.pdf')})
    pages = sorted({urllib.parse.urlparse(l).path for l in p.links if re.match(re.escape(BASE) + r'/\d+/', l)})
    txt = text_of(h)
    return {
        'id': int(pid.group(1)) if pid else None, 'parent': int(parent.group(1)) if parent and parent.group(1) else None,
        'path': path, 'title': t, 'crumbs': crumbs[1:] if crumbs[:1] == ['Home'] else crumbs,
        'html': h, 'text': txt[:20000], 'summary': txt[:280], 'docs': docs, 'links': pages,
        'hash': hashlib.sha1(txt.encode()).hexdigest()[:12],
    }

MONTHS = {m: i for i, m in enumerate(['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'], 1)}

def parse_agendas(body):
    out = []
    # category headings precede each table
    parts = re.split(r'<h2[^>]*aria-controls="category-panel-(\d+)"[^>]*>(.*?)</h2>', body, flags=re.S)
    if len(parts) < 3:  # search results layout: category in a <h2> before tables too
        parts = re.split(r'<h2[^>]*>(?:\s*<[^>]+>)*\s*([^<]{3,80}?)\s*(?:<[^>]+>\s*)*</h2>', body)
        parts = [parts[0]] + sum([[None, parts[i], parts[i + 1]] for i in range(1, len(parts) - 1, 2)], [])
    for i in range(1, len(parts) - 2, 3):
        cat = text_of(parts[i + 1]); chunk = parts[i + 2]
        for row in re.findall(r'<tr[^>]*class="catAgendaRow"[^>]*>(.*?)</tr>', chunk, re.S):
            m = re.search(r'aria-label="Agenda for ([A-Za-z]+) (\d+), (\d{4})"', row)
            if not m:
                m2 = re.search(r'<strong[^>]*>\s*<abbr title="([A-Za-z]+)">\w+</abbr>\s*(\d+),\s*(\d{4})', row)
                if not m2: continue
                mon, day, yr = m2.groups()
            else:
                mon, day, yr = m.groups()
            try:
                d = dt.date(int(yr), dt.datetime.strptime(mon[:3], '%b').month, int(day))
            except ValueError:
                continue
            ag = re.search(r'href="(/AgendaCenter/ViewFile/Agenda/[^"?]+)"', row)
            mi = re.search(r'href="(/AgendaCenter/ViewFile/Minutes/[^"?]+)"', row)
            pk = re.search(r'href="(/AgendaCenter/ViewFile/Agenda/[^"]+\?packet=true)"', row)
            title = re.search(r'aria-describedby="[^"]*">\s*(.*?)\s*</a>', row, re.S)
            posted = re.search(r'Posted\s*<abbr title="([A-Za-z]+)">\w+</abbr>\s*(\d+),\s*(\d{4})', row)
            pd = None
            if posted:
                try: pd = dt.date(int(posted.group(3)), dt.datetime.strptime(posted.group(1)[:3], '%b').month, int(posted.group(2))).isoformat()
                except ValueError: pd = None
            out.append({'body': cat, 'date': d.isoformat(), 'title': text_of(title.group(1)) if title else cat,
                        'agenda': BASE + ag.group(1) if ag else None, 'minutes': BASE + mi.group(1) if mi else None,
                        'packet': BASE + html.unescape(pk.group(1)) if pk else None, 'posted': pd})
    return out

def parse_bids(body):
    out = []
    for blk in re.findall(r'<div class="listItemsRow bid">(.*?)</div>\s*</div>', body, re.S) or re.findall(r'<tr[^>]*>(.*?)</tr>', body, re.S):
        a = re.search(r'href="(Bids\.aspx\?bidID=\d+)"[^>]*>(.*?)</a>', blk, re.S)
        if not a: continue
        close = re.search(r'Closes?:?\s*</?[^>]*>?\s*([^<]+)', blk)
        status = re.search(r'Status:?\s*</?[^>]*>?\s*([^<]+)', blk)
        out.append({'title': text_of(a.group(2)), 'url': BASE + '/' + a.group(1), 'closes': text_of(close.group(1)) if close else '',
                    'status': text_of(status.group(1)) if status else ''})
    return out

def parse_news(body):
    out = []
    for m in re.finditer(r'href="(/CivicAlerts\.aspx\?AID=\d+)"[^>]*>(.*?)</a>', body, re.S):
        t = text_of(m.group(2))
        if t and not any(o['url'].endswith(m.group(1)) for o in out):
            out.append({'title': t, 'url': BASE + m.group(1)})
    return out

# ---------------------------------------------------------------- main
def load(name, default):
    try: return json.load(open(os.path.join(DATA, name)))
    except Exception: return default

def save(name, obj):
    os.makedirs(DATA, exist_ok=True)
    json.dump(obj, open(os.path.join(DATA, name), 'w'), indent=1, ensure_ascii=False)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--cache'); ap.add_argument('--from-cache'); ap.add_argument('--max', type=int, default=600)
    ap.add_argument('--years', type=int, default=7, help='years of agendas/minutes to collect')
    a = ap.parse_args()
    F = Fetcher(cache=a.cache, from_cache=a.from_cache)
    print('crawl delay', F.delay, 's')

    # 1. content pages, seeded from the township's own site map
    sm, _ = F.get('/sitemap')
    seeds = list(dict.fromkeys(re.findall(r'href="(/\d+/[^"#?]+)"', sm or '')))
    queue, seen, pages = list(seeds), set(), {}
    while queue and len(seen) < a.max:
        path = queue.pop(0)
        if path.lower() in seen: continue
        seen.add(path.lower())
        body, final = F.get(path)
        if not body: continue
        fpath = urllib.parse.urlparse(final).path or path
        p = parse_page(body, fpath)
        if not p['id'] or p['id'] in pages: continue
        if len(p['text']) < 20 and not p['links']: continue
        pages[p['id']] = p
        for l in p['links']:
            if l.lower() not in seen: queue.append(l)
    print(len(pages), 'pages')

    # 2. agendas & minutes, year by year
    meetings = {}
    this = NOW.year
    for y in range(this - a.years + 1, this + 1):
        q = f'/AgendaCenter/Search/?term=&CIDs=all&startDate=01/01/{y}&endDate=12/31/{y}&dateRange=&dateSelector='
        body, _ = F.get(q)
        for m in parse_agendas(body or ''):
            meetings[m['agenda'] or (m['body'] + m['date'])] = m
    if not meetings:  # fall back to the landing page (current year)
        body, _ = F.get('/AgendaCenter')
        for m in parse_agendas(body or ''): meetings[m['agenda'] or (m['body'] + m['date'])] = m
    meetings = sorted(meetings.values(), key=lambda m: (m['date'], m['body']), reverse=True)
    print(len(meetings), 'meetings')

    # 3. optional modules, only where robots.txt allows our user agent
    bids = news = None
    if F.allowed(BASE + '/Bids.aspx'):
        body, _ = F.get('/Bids.aspx'); bids = parse_bids(body or '')
        for b in bids:
            bb, _ = F.get(b['url'])
            if bb:
                seg = bb[bb.find('id="moduleContent"'):bb.find('<!-- Footer')]
                c = Clean(); c.feed(seg); b['docs'] = sorted({l for l in c.links if '/DocumentCenter/' in l})
    if F.allowed(BASE + '/CivicAlerts.aspx'):
        body, _ = F.get('/CivicAlerts.aspx'); news = parse_news(body or '')[:40]

    # 4. change log against the previous run
    old = {p['id']: p for p in load('pages.json', [])}
    changes = load('changes.json', [])
    stamp = NOW.strftime('%Y-%m-%dT%H:%MZ')
    for pid, p in pages.items():
        o = old.get(pid)
        p['first_seen'] = o.get('first_seen', stamp) if o else stamp
        p['changed'] = (o.get('changed', stamp) if o and o.get('hash') == p['hash'] else stamp)
        if o is None and old: changes.append({'when': stamp, 'kind': 'new page', 'title': p['title'], 'url': BASE + p['path'], 'id': pid})
        elif o and o.get('hash') != p['hash']: changes.append({'when': stamp, 'kind': 'page updated', 'title': p['title'], 'url': BASE + p['path'], 'id': pid})
    if old and len(pages) > 0.6 * len(old):  # don't report mass removals from a partial crawl
        for pid, o in old.items():
            if pid not in pages: changes.append({'when': stamp, 'kind': 'page removed', 'title': o['title'], 'url': BASE + o['path'], 'id': pid})
    oldm = {m['agenda'] or m['date'] + m['body']: m for m in load('meetings.json', [])}
    for m in meetings:
        k = m['agenda'] or m['date'] + m['body']; o = oldm.get(k)
        if oldm and o is None: changes.append({'when': stamp, 'kind': 'agenda posted', 'title': f"{m['title']} — {m['date']}", 'url': m['agenda']})
        if o is not None and m['minutes'] and not o.get('minutes'): changes.append({'when': stamp, 'kind': 'minutes posted', 'title': f"{m['body']} minutes — {m['date']}", 'url': m['minutes']})
    if bids is not None:
        oldb = {b['url'] for b in load('bids.json', [])}
        for b in bids:
            if oldb and b['url'] not in oldb: changes.append({'when': stamp, 'kind': 'bid / RFP posted', 'title': b['title'], 'url': b['url']})
    changes = changes[-500:]

    docs = {}
    for p in pages.values():
        for d in p['docs']: docs.setdefault(d, set()).add(p['id'])
    # The township's Terms of Use don't permit copying its content, so we publish only
    # facts and links (title, address, breadcrumb, linked documents) plus a fingerprint
    # used to notice changes. The text itself is never stored or republished.
    slim = [{k: p[k] for k in ('id', 'parent', 'path', 'title', 'crumbs', 'docs', 'hash', 'first_seen', 'changed')} for p in pages.values()]
    save('pages.json', sorted(slim, key=lambda p: p['id']))
    save('meetings.json', meetings)
    if bids is not None: save('bids.json', bids)
    if news is not None: save('news.json', news)
    save('documents.json', [{'url': d, 'pages': sorted(v)} for d, v in sorted(docs.items())])
    save('changes.json', changes)
    save('sync.json', {'checked': stamp, 'pages': len(pages), 'meetings': len(meetings), 'requests': F.count,
                       'bids': None if bids is None else len(bids), 'news': None if news is None else len(news),
                       'source': BASE, 'user_agent': F.ua})
    print('done:', F.count, 'requests')

if __name__ == '__main__':
    main()
