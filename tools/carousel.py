#!/usr/bin/env python3
"""LinkedIn document carousel: intro + narrative slides + PNG cards + outro, as one PDF.

usage: carousel.py --since D [--until D] --profile gc|eustack|personal --spec spec.json --out out.pdf [--slugs a,b]
spec.json (written by Claude each run, reviewed by Gianluca):
 {"intro":{"kicker":"","headline":"","sub":""},
  "narrative":[{"title":"","body":["line","line"],"basis":"cards"|"analysis"}],   # shown after intro
  "outro":{"headline":"","body":["line"],"cta":""}}
intro may carry "art": an HTML graphic shown under the headline.
Rules: euTech==True only for eustack; cards newest first; Build EUStack mark is the large brand on eustack
slides, GcTechAllies only small; narrative slides marked basis "analysis" get a small "Our analysis" tag.
Pages are 1200x1600. Deals with no card file are listed, never dropped silently.
"""
import argparse, base64, glob, json, os, sys, tempfile
from PIL import Image
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ap = argparse.ArgumentParser()
ap.add_argument('--since', required=True); ap.add_argument('--until', default='9999')
ap.add_argument('--profile', choices=['gc', 'eustack', 'personal'], default='gc')
ap.add_argument('--slugs', default=''); ap.add_argument('--spec'); ap.add_argument('--out', required=True)
a = ap.parse_args()
d = json.load(open(f'{R}/partnerships-data.json'))
items = d if isinstance(d, list) else next(v for v in d.values() if isinstance(v, list))
sel = [i for i in items if a.since <= i['announcedDate'] <= a.until]
if a.slugs: sel = [i for i in sel if i['slug'] in a.slugs.split(',')]
if a.profile == 'eustack': sel = [i for i in sel if i.get('euTech') is True]
sel.sort(key=lambda i: i['announcedDate'], reverse=True)
W, H, NAVY, TEAL, GOLD = 1200, 1600, '#0b1b3f', '#27a9bb', '#f2b705'
spec = json.load(open(a.spec)) if a.spec else {}
b64 = lambda p: 'data:image/png;base64,' + base64.b64encode(open(f'{R}/{p}', 'rb').read()).decode()
EU, GC = b64('assets/eustack-mark.png'), b64('tools/logo.png')
def brand():
    if a.profile == 'eustack':   # EUStack large, GcTechAllies small and quiet
        return (f'<div class=b><img src="{EU}" style="height:150px;border-radius:24px"><span class=bn>Build EUStack</span></div>',
                f'<div class=sm>by <img src="{GC}" style="height:26px;vertical-align:middle"> GcTechAllies</div>')
    if a.profile == 'gc':
        return (f'<div class=b><img src="{GC}" style="height:110px"><span class=bn>GcTechAllies</span></div>', '')
    return ('<div class=b><span class=bn>Gianluca Caccamo</span></div>',
            f'<div class=sm>with <img src="{GC}" style="height:26px;vertical-align:middle"> GcTechAllies</div>')
CSS = f"""*{{box-sizing:border-box}}body{{margin:0;width:{W}px;height:{H}px;background:linear-gradient(160deg,{NAVY},#12306b);
color:#fff;font-family:Inter,Helvetica,Arial,sans-serif;padding:90px;display:flex;flex-direction:column}}
.b{{display:flex;align-items:center;gap:28px}}.bn{{font-size:46px;font-weight:800;letter-spacing:.5px}}
.sm{{font-size:26px;opacity:.7;margin-top:18px}}.k{{color:{TEAL};font-size:34px;font-weight:700;letter-spacing:3px;text-transform:uppercase;margin-top:110px}}
h1{{font-size:98px;line-height:1.05;margin:34px 0;font-weight:800}}h2{{font-size:76px;line-height:1.08;margin:0 0 50px;font-weight:800}}
p{{font-size:42px;line-height:1.35;margin:0 0 30px;opacity:.95}}.sub{{font-size:46px;opacity:.85}}.tag{{display:inline-block;border:2px solid {GOLD};color:{GOLD};
padding:6px 20px;border-radius:30px;font-size:26px;margin-bottom:30px;align-self:flex-start}}.cta{{margin-top:auto;font-size:44px;font-weight:700;color:{TEAL}}}
.bar{{height:10px;width:220px;background:{TEAL};border-radius:5px;margin-top:40px}}.stripe{{margin-top:auto;display:flex;gap:14px}}.stripe i{{height:14px;flex:1;border-radius:7px;background:{TEAL};opacity:.5}}"""
def page(body): return f'<html><head><meta charset=utf8><style>{CSS}</style></head><body>{body}</body></html>'
def intro(s):
    big, small = brand()
    return page(f'{big}{small}<div class=k>{s.get("kicker","")}</div><h1>{s.get("headline","")}</h1><div class="sub">{s.get("sub","")}</div><div class=bar></div>{s.get("art","")}<div class=stripe><i></i><i></i><i></i><i></i></div>')
def narr(s):
    tag = '<div class=tag>Our analysis</div>' if s.get('basis') == 'analysis' else ''
    return page(f'{tag}<h2 style="margin-top:80px">{s["title"]}</h2>' + ''.join(f'<p>{x}</p>' for x in s['body']))
def outro(s):
    big, small = brand()
    return page(f'{big}{small}<h2 style="margin-top:110px">{s.get("headline","")}</h2>' + ''.join(f'<p>{x}</p>' for x in s.get('body', [])) + f'<div class=cta>{s.get("cta","")}</div>')
htmls = []
if spec.get('intro'): htmls.append(intro(spec['intro']))
htmls += [narr(n) for n in spec.get('narrative', [])]
cards, missing = [], []
for i in sel:
    m = os.path.join(R, 'card-uploads', '*'); norm = lambda t: t.replace('-', '').replace('_', '').lower()
    f = [x for x in glob.glob(f'{m}/*.png') if norm(os.path.basename(x)[:-4]) == norm(i['slug'])]
    if f: cards.append(f[0]); print('+', i['announcedDate'], i['slug'])
    else: missing.append(i['slug'])
for s in missing: print('! NO CARD FILE:', s)
if spec.get('outro'): tail = [outro(spec['outro'])]
else: tail = []
from playwright.sync_api import sync_playwright
tmp = tempfile.mkdtemp(); gen = {}
with sync_playwright() as p:
    br = p.chromium.launch(); pg = br.new_page(viewport={'width': W, 'height': H})
    for n, h in enumerate(htmls + tail):
        pg.set_content(h); fn = f'{tmp}/s{n}.png'; pg.screenshot(path=fn); gen[n] = fn
    br.close()
def card_page(fp):
    c = Image.open(fp).convert('RGB'); s = min(W / c.width, H / c.height)
    c = c.resize((int(c.width * s), int(c.height * s)), Image.LANCZOS)
    pgm = Image.new('RGB', (W, H), (11, 27, 63)); pgm.paste(c, ((W - c.width) // 2, (H - c.height) // 2)); return pgm
pages = [Image.open(gen[n]).convert('RGB') for n in range(len(htmls))] + [card_page(c) for c in cards] + \
        [Image.open(gen[len(htmls) + k]).convert('RGB') for k in range(len(tail))]
if not pages: sys.exit('no pages')
pages[0].save(a.out, save_all=True, append_images=pages[1:], resolution=150)
os.makedirs(a.out[:-4] + '_pages', exist_ok=True)
for n, im in enumerate(pages, 1): im.save(f'{a.out[:-4]}_pages/{n:02d}.png')
print(f'{len(pages)} pages ({len(cards)} cards) -> {a.out}')
