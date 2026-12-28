#!/usr/bin/env python3
"""Link audit for the partnership feed. Run on every digest run and after any card fix.
usage: check_links.py [--since YYYY-MM-DD] [--live]
Structural checks (always): company chips have a website in company-directory.json; sourceUrl present/https;
 similarDeals lines well-formed, our-card slugs exist; shareUrl == /deal/<slug>; cardImageUrl present.
--live: GET every unique URL (sourceUrl, company sites, external similar-deal links). Links that end on another
 domain are listed as MOVED. Run it on GitHub with the manual "Check feed links" workflow. Hosts the sandbox
 proxy refuses are reported as UNVERIFIED (check those in Chrome), never as OK.
Exit code 1 if any ERROR."""
import argparse, json, os, re, sys, urllib.request, urllib.parse, concurrent.futures as cf
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ap = argparse.ArgumentParser(); ap.add_argument('--since', default='0000'); ap.add_argument('--live', action='store_true'); ap.add_argument('--backlog', action='store_true'); a = ap.parse_args()
d = json.load(open(f'{R}/partnerships-data.json'))
items = d if isinstance(d, list) else next(v for v in d.values() if isinstance(v, list))
cd = json.load(open(f'{R}/company-directory.json')); slugs = {i['slug'] for i in items}
sel = items  # everything is checked; deals before --since report as WARN (backlog), not ERROR
err, warn, urls = [], [], {}
date_of = {i['slug']: i['announcedDate'] for i in items}
class Sink(list):
    def append(self, m):
        super().append(m)

def url(u, who):
    if u: urls.setdefault(u, []).append(who)
for i in sel:
    s = i['slug']
    for c in [x.strip() for x in i['companies'].split(',') if x.strip()]:
        e = cd.get(c)
        if e is None: err.append(f'{s}: company "{c}" not in company-directory.json (chip has no flag or link)')
        elif not e.get('site'): err.append(f'{s}: company "{c}" has no website in directory (chip has no link)')
        else: url('https://' + re.sub(r'^https?://', '', e['site']), f'{s}: chip {c}')
    su = i.get('sourceUrl') or ''
    if not su: err.append(f'{s}: no sourceUrl')
    elif not su.startswith('https://'): err.append(f'{s}: sourceUrl not https: {su[:60]}')
    else: url(su, f'{s}: source')
    if i.get('shareUrl') != f'https://www.gctechallies.com/deal/{s}': err.append(f'{s}: shareUrl does not match slug: {i.get("shareUrl")}')
    if not (i.get('cardImageUrl') or '').startswith('https://static.wixstatic.com/media/'): err.append(f'{s}: missing/odd cardImageUrl')
    for ln in [l for l in (i.get('similarDeals') or '').split('\n') if l.strip()]:
        p = [x.strip() for x in ln.split('|')]
        if len(p) < 5: err.append(f'{s}: similarDeals line malformed: {ln[:70]}'); continue
        u, sl = p[2], p[3]
        if sl and sl not in slugs: err.append(f'{s}: similar deal slug "{sl}" is not in the feed (link to our card would break)')
        elif sl and u != f'https://www.gctechallies.com/deal/{sl}': err.append(f'{s}: similar deal "{p[0]}" url does not match its slug')
        elif not sl:
            if not u.startswith('https://'): err.append(f'{s}: similar deal "{p[0]}" has no usable url')
            else: url(u, f'{s}: similar {p[0]}')
unver, empties = [], []
if a.live:
    def base(x):   # last two labels of the host, three for names such as co.uk
        h = (urllib.parse.urlparse(x).hostname or '').split('.')
        return '.'.join(h[-3:] if len(h) > 2 and h[-2] in ('co', 'com', 'org', 'gov', 'ac') else h[-2:])
    moved = []
    def chk(u):
        gone = None
        for m in ('HEAD', 'GET'):
            try:
                r = urllib.request.urlopen(urllib.request.Request(u, method=m, headers={'User-Agent': 'Mozilla/5.0'}), timeout=15)
                if base(r.geturl()) != base(u): return u, 'moved', r.geturl()
                if any('chip' in w for w in urls[u]):   # a company site that answers 200 but serves an empty page looks broken to a visitor (e.g. honhai.com needs /en-us/)
                    try:
                        body = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=15).read(4096)
                        if len(body.strip()) < 200: return u, 'empty', len(body)
                    except Exception: pass
                return u, 'ok', r.status
            except urllib.error.HTTPError as e:
                if m == 'HEAD' and e.code in (403, 404, 405, 410, 429):   # some sites answer HEAD wrongly, so confirm with a full load
                    gone = e.code if e.code in (404, 410) else None; continue
                code = e.code if e.code in (404, 410) else gone or e.code
                home = urllib.parse.urlparse(u).path in ('', '/') and '?' not in u   # 'not found' on a home page is a bot block (e.g. nxp.com), open it in a browser
                return u, ('bad' if code in (404, 410) and not home else 'unverified'), code   # only 'not found' proves a dead page; bot blocks and server hiccups do not
            except Exception as e:
                # on GitHub there is no sandbox proxy, so a name that does not resolve is a dead link
                dead = os.environ.get('GITHUB_ACTIONS') and re.search(r'Name or service not known|No address associated', str(e))
                return u, ('bad' if dead else 'unverified'), str(e)[:60]
        return u, 'unverified', 'blocked'
    with cf.ThreadPoolExecutor(8) as ex:
        for u, st, code in ex.map(chk, list(urls)):
            if st == 'bad': err.append(f'DEAD {code}: {u}  <- {urls[u][0]}')
            elif st == 'unverified': unver.append((u, urls[u][0], code))
            elif st == 'moved': moved.append((u, urls[u][0], code))
            elif st == 'empty': empties.append((u, urls[u][0], code))
print(f'{len(sel)} deals, {len(urls)} unique links checked structurally' + (f', {len(unver)} not verifiable automatically' if a.live else ''))
def old(m): return date_of.get(m.split(':')[0], '9999') < a.since
hard = [e for e in err if not old(e)]; back = [e for e in err if old(e)]
print(f'{len(back)} backlog issues on deals before {a.since} (WARN, not blocking)')
for e in hard: print('ERROR', e)
if '--backlog' in sys.argv: [print('WARN', e) for e in back]
for u, w, c in (moved if a.live else []): print('MOVED to another domain (check it is the same company)', u, '->', c, '<-', w)
for u, w, c in empties: print('WARN EMPTY-LOOKING PAGE (first 4 KB almost empty; open it in a browser, some are only JS shells)', u, '<-', w)
for u, w, c in unver[:200]: print('UNVERIFIED', c, u, '<-', w)
print('RESULT:', 'FAIL' if hard else 'PASS', f'({len(hard)} errors in window)'); sys.exit(1 if hard else 0)
