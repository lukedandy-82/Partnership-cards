#!/usr/bin/env python3
"""Build the Wix digest email (MJML) in the brand look.
usage: build_email.py old.mjml out.mjml  -- reuses blurbs/titles/meta lines from an earlier build.
Order: HERO first, then HEAVY (well-known names), then the rest. EU deals (euTech) carry the Build EUStack badge."""
import re, sys, json, html
old, out = sys.argv[1], sys.argv[2]
m = open(old).read()
BASE = 'https://www.gctechallies.com/deal/'
HERO = 'meta-sainsbury-s-argos-jd-sports-2026-11-24'
HEAVY = ['tensorwave-openai-2026-11-16', 'apple-openevidence-2026-11-15', 'tec-do-tencent-cloud-2026-11-26',
         'great-ormond-street-hospital-hyland-amazon-web-services-2026-11-24',
         'atal-innovation-mission-microsoft-india-samhita-cgf-2026-11-20']
REST = ['onbuy-octopia-2026-11-25', 'dariohealth-webmd-health-services-2026-11-19',
        'bahrain-bourse-infiniteware-2026-11-24', 'solarigo-systems-wisol-ensto-maviko-2026-11-24',
        'wilco-samaipata-2026-11-19']
EU = {'solarigo-systems-wisol-ensto-maviko-2026-11-24', 'wilco-samaipata-2026-11-19'}
IMG = {'badge': 'https://static.wixstatic.com/media/5f6b28_feef4ac729204b4da66f9ddc13171315~mv2.png',
       'gc': 'https://static.wixstatic.com/media/5f6b28_91b4a5440c564893a22e3e9fea92b2e5~mv2.png'}
NAVY, PANEL, TEAL, INK, SUB, LT = '#050d2a', '#0a1a4a', '#27a9bb', '#eaf4ff', '#b8d4ee', '#6fe0ee'

def grab(slug):
    secs = re.findall(r'<mj-section.*?</mj-section>', m, flags=re.S)
    s = next(x for x in secs if BASE + slug + '"' in x and 'Share this deal' in x)
    meta = re.search(r'letter-spacing="0.5px"[^>]*>([^<]*)</mj-text>', s).group(1)
    t = re.search(r'font-size="17px"[^>]*><a href="[^"]+">([^<]*)</a>', s)
    title = t.group(1) if t else html.unescape(re.search(r'<mj-image src="[^"]+"[^>]*alt="([^"]*)"', s).group(1)).replace('&', '&amp;')
    blurb = re.search(r'font-size="14px" line-height="1.5" color="#3a4660" padding="0 0 10px 0">(.*?)</mj-text>', s, flags=re.S).group(1)
    li = re.search(r'href="(https://www.linkedin.com/sharing[^"]+)"', s).group(1)
    x = re.search(r'href="(https://twitter.com/intent[^"]+)"', s).group(1)
    img = re.search(r'<mj-image src="([^"]+)"', s)
    return dict(slug=slug, meta=meta, title=title, blurb=blurb, li=li, x=x, img=img and img.group(1))

def deal(d, hero=False):
    u = BASE + d['slug']
    badge = ''
    if d['slug'] in EU:
        badge = f'<mj-image src="{IMG["badge"]}" href="https://www.gctechallies.com/build-eustack" alt="Build EUStack" width="170px" align="left" padding="0 0 8px 0"></mj-image>'
    card = ''
    if d['img']:
        card = f'<mj-image src="{d["img"]}" href="{u}" alt="{html.escape(d["title"])}" padding="0 0 12px 0" border-radius="8px"></mj-image>'
    return (f'<mj-section background-color="{PANEL}" padding="0 16px"><mj-column padding="16px 14px" border-left="4px solid {TEAL}" border-bottom="1px solid #1c3070">'
            f'<mj-text font-size="11px" color="{TEAL}" font-weight="bold" letter-spacing="1px" padding="0 0 6px 0">{d["meta"]}</mj-text>{badge}'
            f'<mj-text font-size="18px" font-weight="bold" line-height="1.3" color="{INK}" padding="0 0 6px 0"><a href="{u}" style="color:{INK};text-decoration:none">{d["title"]}</a></mj-text>'
            f'<mj-text font-size="14px" line-height="1.55" color="{SUB}" padding="0 0 12px 0">{d["blurb"]}</mj-text>{card}'
            f'<mj-button href="{u}" background-color="{TEAL}" color="{NAVY}" font-size="13px" font-weight="bold" border-radius="6px" inner-padding="9px 16px" align="left" padding="0">View the card →</mj-button>'
            f'<mj-text font-size="12px" color="#6f8fb4" padding="10px 0 0 0">Share this deal: <a href="{d["li"]}" style="color:{LT}">LinkedIn</a> · <a href="{d["x"]}" style="color:{LT}">X</a></mj-text>'
            f'</mj-column></mj-section>')

def label(t):
    return (f'<mj-section background-color="{NAVY}" padding="18px 16px 8px"><mj-column><mj-text color="{TEAL}" font-size="12px" font-weight="bold" letter-spacing="2px" padding="0">{t}</mj-text></mj-column></mj-section>')

head = re.search(r'<mj-head>.*?</mj-head>', m, flags=re.S).group(0)
hdr = re.search(r'<mj-section background-color="#050d28".*?</mj-section>', m, flags=re.S).group(0)
hdr = hdr.replace('#050d28', NAVY).replace('#b8d4ee', SUB)
hdr = hdr.replace('Eleven new deals, with the cards to prove it.',
                  'Eleven new deals, with the cards to prove it. Deals with the Build EUStack badge are built entirely by EU-headquartered companies.')
hdr = hdr.replace('</mj-column></mj-section>', '</mj-column></mj-section>', 1)
hdr = hdr.replace('padding="28px 24px 8px"', f'padding="28px 24px 8px" border-bottom="3px solid {TEAL}"')
body = [hdr, label('THE HEAVYWEIGHTS'), deal(grab(HERO), True)] + [deal(grab(s)) for s in HEAVY] + \
       [label('MORE DEALS WORTH A LOOK')] + [deal(grab(s)) for s in REST]
foot = (f'<mj-section background-color="{NAVY}" padding="28px 16px"><mj-column><mj-text color="{INK}" font-size="15px" align="center" padding="0 0 12px 0">All 143 deals live in one place. Filter by sector, region or stage, or just scroll and judge.</mj-text>'
        f'<mj-button href="https://www.gctechallies.com/partnerships" background-color="{TEAL}" color="{NAVY}" font-weight="bold" font-size="14px" border-radius="6px" inner-padding="11px 22px">Browse all 143 deals</mj-button></mj-column></mj-section>')
fwd = re.search(r'href="(mailto:[^"]+)"', m).group(1)
foot += (f'<mj-section background-color="{PANEL}" padding="28px 16px"><mj-column width="50%" padding="0 8px">'
         f'<mj-text font-size="17px" font-weight="bold" color="{INK}" align="center" padding="0 0 6px 0">Enjoyed this? Tell a friend.</mj-text>'
         f'<mj-text font-size="14px" line-height="1.5" color="{SUB}" align="center" padding="0 0 12px 0">Forward it to someone who\'d rather skim than scroll. They\'ll thank you, or at least not unsubscribe.</mj-text>'
         f'<mj-button href="{fwd}" background-color="{TEAL}" color="{NAVY}" font-size="13px" font-weight="bold" border-radius="6px" inner-padding="10px 18px" align="center" padding="0">Forward it to a friend</mj-button></mj-column>'
         f'<mj-column width="50%" padding="0 8px"><mj-text font-size="17px" font-weight="bold" color="{INK}" align="center" padding="0 0 6px 0">Like us on LinkedIn.</mj-text>'
         f'<mj-text font-size="14px" line-height="1.5" color="{SUB}" align="center" padding="0 0 12px 0">We post new deals there too, minus the dramatic subject lines. A like or a follow keeps us honest.</mj-text>'
         f'<mj-button href="https://www.linkedin.com/company/gc-tech-allies/" background-color="#0a66c2" color="#ffffff" font-size="13px" font-weight="bold" border-radius="6px" inner-padding="10px 18px" align="center" padding="0">Follow GcTechAllies</mj-button></mj-column></mj-section>')
foot += (f'<mj-section background-color="{NAVY}" padding="26px 16px 8px" border-top="3px solid {TEAL}"><mj-column>'
         f'<mj-image src="{IMG["gc"]}" href="https://www.gctechallies.com" alt="GcTechAllies" width="220px" padding="0 0 8px 0"></mj-image>'
         f'<mj-text color="#6f8fb4" font-size="12px" align="center" padding="0 0 14px 0">Tech partnerships that matter to Europe · <a href="https://www.gctechallies.com" style="color:{LT}">gctechallies.com</a></mj-text></mj-column></mj-section>')
doc = f'<mjml>{head}<mj-body background-color="{NAVY}" width="600px">' + ''.join(body) + foot + '</mj-body></mjml>'
open(out, 'w').write(doc)
urls = re.findall(r'(?:href|src)="([^"]+)"', doc)
print('urls', len(urls), 'deals', len(body) - 3 - 0)
