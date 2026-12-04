#!/usr/bin/env python3
"""Build a LinkedIn document carousel (PDF) made only of deal PNG cards.

usage: carousel.py --since 2026-11-19 [--until D] --profile {gc,eustack,personal} --out out.pdf [--slugs a,b]
 - profile eustack keeps only deals with euTech == True (Build EUStack flag)
 - order: newest first, oldest last
 - every card is centred on a uniform 1200x1600 navy page so LinkedIn pages match
Prints the included deals and any deal with no card file (never silently dropped).
"""
import argparse, glob, json, os, sys
from PIL import Image
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ap = argparse.ArgumentParser()
ap.add_argument('--since', required=True); ap.add_argument('--until', default='9999')
ap.add_argument('--profile', choices=['gc', 'eustack', 'personal'], default='gc')
ap.add_argument('--slugs', default=''); ap.add_argument('--out', required=True)
a = ap.parse_args()
d = json.load(open(f'{R}/partnerships-data.json'))
items = d if isinstance(d, list) else next(v for v in d.values() if isinstance(v, list))
sel = [i for i in items if a.since <= i['announcedDate'] <= a.until]
if a.slugs: sel = [i for i in sel if i['slug'] in a.slugs.split(',')]
if a.profile == 'eustack': sel = [i for i in sel if i.get('euTech') is True]
sel.sort(key=lambda i: i['announcedDate'], reverse=True)
W, H, BG = 1200, 1600, (11, 27, 63)
pages, missing = [], []
for i in sel:
    m = os.path.join(R, 'card-uploads', i['announcedDate'][:7])
    norm = lambda t: t.replace('-', '').replace('_', '').lower()
    want = norm(i['slug']); f = [x for x in glob.glob(f'{m}/*.png') if norm(os.path.basename(x)[:-4]) == want]
    if not f: missing.append(i['slug']); continue
    c = Image.open(f[0]).convert('RGB')
    s = min(W / c.width, H / c.height); c = c.resize((int(c.width * s), int(c.height * s)), Image.LANCZOS)
    p = Image.new('RGB', (W, H), BG); p.paste(c, ((W - c.width) // 2, (H - c.height) // 2)); pages.append(p)
    print('+', i['announcedDate'], i['slug'])
for s in missing: print('! NO CARD FILE:', s)
if not pages: sys.exit('no pages')
pages[0].save(a.out, save_all=True, append_images=pages[1:], resolution=150)
print(f'{len(pages)} pages -> {a.out}')
