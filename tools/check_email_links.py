#!/usr/bin/env python3
"""Offline checks for a digest email MJML. Live status (200s) is checked separately in Chrome on gctechallies.com.
usage: check_email_links.py email.mjml"""
import re, sys, json, urllib.parse as up
m = open(sys.argv[1]).read()
data = {x['slug']: x for x in json.load(open('partnerships-data.json'))}
urls = [u.replace('&amp;', '&') for u in re.findall(r'(?:href|src)="([^"]+)"', m)]
utm_ok = lambda u: u.split('?')[0]
urls = [utm_ok(u) if u.startswith('https://www.gctechallies.com') else u for u in urls]
bad = 0
deal = sorted({u for u in urls if u.startswith('https://www.gctechallies.com/deal/')})
for u in deal:
    s = u.rsplit('/', 1)[1]
    ok = s in data and data[s]['shareUrl'] == u
    bad += not ok
    li = [x for x in urls if x.startswith('https://www.linkedin.com/sharing') and up.quote(u, safe='') in x]
    xx = [x for x in urls if x.startswith('https://twitter.com/intent') and up.quote(u, safe='') in x]
    ok2 = len(li) == len(xx) <= 1   # short 'Also new' links carry no share links
    bad += not ok2
    print('OK ' if ok and ok2 else 'BAD', s, 'shareUrl', ok, 'share links', ok2)
sources = {x['sourceUrl'] for x in data.values()} | {l.split('|')[2].strip() for x in data.values() for l in (x.get('similarDeals') or '').splitlines() if l.count('|') >= 2}
for u in urls:
    if u in sources or u.startswith('https://wa.me/') or any(x['sourceUrl']==u for x in data.values()) or u.startswith('https://www.vusion') :
        continue   # a deal's own source link
    if u.startswith('https://static.wixstatic.com/') or u.startswith('https://www.gctechallies.com') or u.startswith('https://www.linkedin.com/company/') or u.startswith('mailto:') or u.startswith('https://www.linkedin.com/sharing') or u.startswith('https://twitter.com/intent'):
        continue
    print('UNEXPECTED', u); bad += 1
print('deals', len(deal), 'urls', len(urls), 'problems', bad)
sys.exit(1 if bad else 0)
