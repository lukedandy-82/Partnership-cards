"""Diagram layouts for the 'How the deal works' section of a card.

Each layout turns a `flow` dict (see deals spec) into absolutely positioned HTML plus an SVG layer
inside a 1144px wide container. Different deals use different layouts so each card explains its
own deal shape: chain, venn, pipeline, tree, stages, bridge.
"""
import html

E = html.escape
W = 1144
TEAL = '#5bd5e5'

CSS = '''
.flow{position:relative;margin:0 28px;width:1144px}
.flow .a{position:absolute}
.dsc{border-radius:50%;border:3px solid #fff;display:flex;align-items:center;justify-content:center;box-shadow:0 0 0 6px rgba(255,255,255,.08)}
.dsc.deal{background:radial-gradient(circle,#17788f,#0b3d63);border:4px solid #5bd5e5;box-shadow:0 0 0 10px rgba(91,213,229,.12)}
.dsc.out{background:#0b2a5c;border:4px dashed #5bd5e5;box-shadow:none}
.lb{text-align:center}
.lb .nb{display:inline-block;color:#fff;font-weight:700;font-size:14px;letter-spacing:.06em;text-transform:uppercase;border:2px solid #fff;border-radius:6px;padding:1px 9px;margin-bottom:6px}
.lb .l1{font-size:21px;font-weight:600;line-height:1.25;color:#eaf4ff}
.lb .l2{font-size:17px;line-height:1.3;color:#b8d4ee;margin-top:5px}
.lb.big .l1{font-size:24px;font-weight:700;color:#fff}
.pth{fill:none;stroke:#5bd5e5;stroke-width:4;stroke-linecap:round}
.chev{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:6px;color:#fff;text-align:center;padding:0 44px}
.chev b{font-size:21px;line-height:1.15}
.pill{display:flex;align-items:center;gap:12px;border-radius:40px;padding:10px 22px;font-size:20px;font-weight:600;color:#eaf4ff}
.bank{border:3px solid;border-radius:16px;background:#060f33;overflow:hidden}
.bank .hd{display:flex;align-items:center;justify-content:center;gap:10px;color:#fff;font-weight:700;font-size:20px;padding:8px 0;text-transform:uppercase}
.bank .hd img{width:28px;height:20px;border-radius:3px;box-shadow:0 0 0 1px rgba(255,255,255,.55)}
'''


class Ctx:
    def __init__(self, cs, icon, flag):
        self.cs, self.icon, self.flag = cs, icon, flag
        self.svg = []
        self.els = []

    def color(self, n):
        return self.cs[n['co']]['color'] if 'co' in n else '#17788f'

    def badge(self, n):
        return self.cs[n['co']]['badge'] if 'co' in n else None

    def disc(self, x, y, r, ic, bg, kind='', isz=None):
        isz = isz or int(r * 0.95)
        self.els.append(f'<div class="a dsc {kind}" style="left:{x-r}px;top:{y-r}px;width:{2*r}px;height:{2*r}px;background:{bg}">{self.icon(ic, isz)}</div>' if not kind else
                        f'<div class="a dsc {kind}" style="left:{x-r}px;top:{y-r}px;width:{2*r}px;height:{2*r}px">{self.icon(ic, isz)}</div>')

    def label(self, x, y, w, l1, l2=None, badge=None, color=None, big=False):
        b = f'<div class="nb" style="background:{color}">{E(badge)}</div><br>' if badge else ''
        s = f'<div class="l2">{E(l2)}</div>' if l2 else ''
        self.els.append(f'<div class="a lb{" big" if big else ""}" style="left:{x-w/2}px;top:{y}px;width:{w}px">{b}<div class="l1">{E(l1)}</div>{s}</div>')

    def arrow(self, d):
        self.svg.append(f'<path d="{d}" class="pth" marker-end="url(#ah)"/>')

    def render(self, H):
        return (f'<div class="flow" style="height:{H}px"><svg width="{W}" height="{H}" style="position:absolute;left:0;top:0">'
                '<defs><marker id="ah" markerWidth="10" markerHeight="10" refX="8" refY="5" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#5bd5e5"/></marker></defs>'
                + ''.join(self.svg) + '</svg>' + ''.join(self.els) + '</div>')


def chain(c, f):
    nodes = f['nodes']; n = len(nodes)
    H = 270; y = 90; r = 52
    xs = [120 + i * (W - 240) / (n - 1) for i in range(n)]
    for i, (x, nd) in enumerate(zip(xs, nodes)):
        kind = nd.get('kind', '')
        c.disc(x, y, r, nd['icon'], c.color(nd), kind)
        c.label(x, y + r + 16, 250, nd['label'], nd.get('sub'), c.badge(nd), c.color(nd))
        if i < n - 1:
            c.arrow(f'M {x+r+14} {y} L {xs[i+1]-r-18} {y}')
    return c.render(H)


def venn(c, f):
    H = 410
    a, b = f['a'], f['b']
    ay = 175
    ax, bx, rr = 250, 390, 125
    c.svg.append(f'<circle cx="{ax}" cy="{ay}" r="{rr}" fill="{c.color(a)}" fill-opacity=".5" stroke="{c.color(a)}" stroke-width="4"/>')
    c.svg.append(f'<circle cx="{bx}" cy="{ay}" r="{rr}" fill="{c.color(b)}" fill-opacity=".5" stroke="{c.color(b)}" stroke-width="4"/>')
    c.els.append(f'<div class="a" style="left:{ax-45-27}px;top:{ay-27}px">{c.icon(a["icon"],54)}</div>')
    c.els.append(f'<div class="a" style="left:{bx+45-27}px;top:{ay-27}px">{c.icon(b["icon"],54)}</div>')
    jx = (ax + bx) / 2
    c.disc(jx, ay, 32, f['joint']['icon'], '#17788f', 'deal', 34)
    c.label(jx, 4, 220, f['joint']['label'])
    c.svg.append(f'<path d="M {jx} 40 L {jx} {ay-52}" class="pth" style="stroke-width:3"/>')
    c.label(ax - 45, ay + rr + 14, 230, a['label'], None, c.badge(a), c.color(a))
    c.label(bx + 45, ay + rr + 14, 230, b['label'], None, c.badge(b), c.color(b))
    ox = 780
    c.arrow(f'M {bx+rr+16} {ay} L {ox-82} {ay}')
    o = f['outcome']
    c.disc(ox, ay, 66, o['icon'], '', 'out', 56)
    c.label(ox, ay + 78, 290, o['label'], o.get('sub'), big=True)
    cx = 960
    for k, cu in enumerate(f['customers']):
        cy = ay - 72 + k * 144
        c.svg.append(f'<path d="M {ox+70} {ay} C {ox+120} {ay}, {cx-90} {cy}, {cx-40} {cy}" class="pth" marker-end="url(#ah)" style="stroke-width:3"/>')
        c.disc(cx, cy, 28, cu['icon'], '#0b2a5c', 'out', 30)
        c.label(cx + 100, cy - 14, 140, cu['label'])
    return c.render(H)


def pipeline(c, f):
    H = 330
    y = 120
    src, gate, dst, users = f['src'], f['gate'], f['dst'], f['users']
    sx, gx, dx, ux = 110, 400, 700, 960
    c.svg.append(f'<rect x="{sx}" y="{y-34}" width="{dx-sx}" height="68" rx="34" fill="rgba(91,213,229,.14)" stroke="#5bd5e5" stroke-width="3"/>')
    for px in (200, 285, 520, 610):
        c.els.append(f'<div class="a" style="left:{px-14}px;top:{y-14}px;opacity:.6">{c.icon("file-text",28,1.6)}</div>')
    c.disc(sx, y, 54, src['icon'], c.color(src))
    c.label(sx, y + 70, 240, src['label'], None, c.badge(src), c.color(src))
    c.disc(gx, y, 50, gate['icon'], '', 'deal', 46)
    c.label(gx, y + 66, 240, gate['label'], gate.get('sub'), big=True)
    c.disc(dx, y, 54, dst['icon'], c.color(dst))
    c.label(dx, y + 70, 250, dst['label'], None, c.badge(dst), c.color(dst))
    c.arrow(f'M {dx+68} {y} L {ux-96} {y}')
    for k, (ox, oy) in enumerate([(ux - 44, y + 18), (ux, y - 22), (ux + 44, y + 18)]):
        c.disc(ox, oy, 30, 'user', '#0b2a5c', 'out', 30)
    c.label(ux, y + 70, 270, users['label'])
    return c.render(H)


def tree(c, f):
    H = 455
    p = f['parents']; ch = f['child']
    xs = [290, 854]
    for x, nd in zip(xs, p):
        c.disc(x, 66, 52, nd['icon'], c.color(nd))
        c.label(x, 130, 430, nd['label'], None, c.badge(nd), c.color(nd))
    bx, by, bw, bh = 572, 352, 380, 110
    c.svg.append(f'<rect x="{bx-bw/2}" y="{by-bh/2}" width="{bw}" height="{bh}" rx="20" fill="#0b2a5c" stroke="#5bd5e5" stroke-width="4" stroke-dasharray="10 8"/>')
    c.arrow(f'M {xs[0]} 250 C {xs[0]} 340, 300 {by}, {bx-bw/2-6} {by}')
    c.arrow(f'M {xs[1]} 250 C {xs[1]} 340, 844 {by}, {bx+bw/2+6} {by}')
    c.els.append(f'<div class="a" style="left:{bx-bw/2+20}px;top:{by-30}px">{c.icon(ch["icon"],60)}</div>')
    c.els.append(f'<div class="a lb" style="left:{bx-bw/2+92}px;top:{by-34}px;width:{bw-104}px;text-align:left"><div class="l1" style="font-weight:700;color:#fff">{E(ch["label"])}</div><div class="l2">{E(ch["sub"])}</div></div>')
    c.els.append(f'<div class="a pill" style="left:{bx-90}px;top:{by-bh/2-22}px;width:180px;justify-content:center;padding:4px 0;font-size:16px;letter-spacing:.06em;background:#17788f;border:3px solid #5bd5e5">{E(ch["tag"].upper())}</div>')
    return c.render(H)


def stages(c, f):
    H = 350
    st = f['stages']; n = len(st)
    cw, step, top, h = 300, (W - 300) / (n - 1), 50, 130
    for i, s in enumerate(st):
        x = i * step
        if s.get('out'):
            bg = 'rgba(11,42,92,1)'; border = 'border:3px dashed #5bd5e5;'
        elif s.get('both'):
            bg = f'linear-gradient(90deg,{c.cs[0]["color"]},{c.cs[1]["color"]})'; border = ''
        else:
            bg = c.color(s); border = ''
        left = 'polygon(0 0,calc(100% - 30px) 0,100% 50%,calc(100% - 30px) 100%,0 100%)' if i == 0 else 'polygon(0 0,calc(100% - 30px) 0,100% 50%,calc(100% - 30px) 100%,0 100%,30px 50%)'
        if i == n - 1:
            left = 'polygon(0 0,100% 0,100% 100%,0 100%,30px 50%)'
        c.els.append(f'<div class="a chev" style="left:{x}px;top:{top}px;width:{cw}px;height:{h}px;background:{bg};clip-path:{left};{border}">{c.icon(s["icon"],38)}<b>{E(s["title"])}</b></div>')
        owner = c.cs[s['co']]['badge'] if 'co' in s else ('Both' if s.get('both') else 'Result')
        ocol = c.color(s) if 'co' in s else '#17788f'
        c.label(x + cw / 2 - 8, top - 40, 200, '', None, owner, ocol)
        c.label(x + cw / 2 - 8, top + h + 14, 250, s['cap'])
    b = f['banner']
    c.els.append(f'<div class="a pill" style="left:{W/2-300}px;top:{top+h+86}px;width:600px;justify-content:center;background:#17788f;border:3px solid #5bd5e5">{c.icon(b["icon"],30)}<span>{E(b["text"])}</span></div>')
    return c.render(H)


def bridge(c, f):
    H = 400
    L, R = f['left'], f['right']
    bw, bh, top = 340, 250, 20
    for nd, x in ((L, 0), (R, W - bw)):
        co = c.cs[nd['co']]
        c.els.append(f'<div class="a bank" style="left:{x}px;top:{top}px;width:{bw}px;height:{bh}px;border-color:{co["color"]}"><div class="hd" style="background:{co["color"]}"><img src="{c.flag(co["iso"])}">{E(co["badge"])}</div></div>')
        c.disc(x + bw / 2, top + 100, 40, nd['icon'], co['color'])
        c.els.append(f'<div class="a lb" style="left:{x+14}px;top:{top+152}px;width:{bw-28}px"><div class="l1">{E(nd["label"])}</div></div>')
    mx = W / 2
    dy = 150
    c.svg.append(f'<path d="M {bw+6} {dy} L {W-bw-6} {dy}" stroke="#5bd5e5" stroke-width="12" stroke-linecap="round" fill="none"/>')
    c.svg.append(f'<path d="M {bw+36} {dy+6} Q {mx} {dy+120} {W-bw-36} {dy+6}" stroke="#5bd5e5" stroke-width="6" fill="none"/>')
    for k in range(1, 6):
        x = bw + 36 + k * (W - 2 * bw - 72) / 6
        t = (x - (bw + 36)) / (W - 2 * bw - 72)
        yy = (1 - t) ** 2 * (dy + 6) + 2 * (1 - t) * t * (dy + 120) + t ** 2 * (dy + 6)
        c.svg.append(f'<path d="M {x} {dy+6} L {x} {yy-1}" stroke="#5bd5e5" stroke-width="3" opacity=".7"/>')
    c.arrow(f'M {bw+16} {dy-34} L {mx-70} {dy-34}')
    c.svg.append(f'<path d="M {W-bw-16} {dy-34} L {mx+70} {dy-34}" class="pth" marker-end="url(#ah)"/>')
    d = f['deal']
    c.disc(mx, dy-34, 40, d['icon'], '', 'deal', 40)
    c.label(mx, dy + 74, 330, d['label'], d.get('sub'), big=True)
    o = f['outcome']
    c.els.append(f'<div class="a pill" style="left:{mx-390}px;top:{bh+top+28}px;width:780px;justify-content:center;background:#0b2a5c;border:3px dashed #5bd5e5">{c.icon(o["icon"],30)}<span>{E(o["label"])}<span style="color:#b8d4ee;font-weight:400"> · {E(o["sub"])}</span></span></div>')
    return c.render(H)


LAYOUTS = dict(chain=chain, venn=venn, pipeline=pipeline, tree=tree, stages=stages, bridge=bridge)


def build_flow(card, icon, flag):
    f = card['flow']
    c = Ctx(card['companies'], icon, flag)
    body = LAYOUTS[f['type']](c, f)
    return '<div class="band"><span class="ico">&#8644;</span>HOW THE DEAL WORKS</div>' + body
