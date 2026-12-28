#!/usr/bin/env python3
"""Digest newsletter (MJML) built from the feed data plus a small spec of copy.
usage: digest_email.py spec.json out.mjml
spec: date, preheader, headline, intro[], featured{slug,heading,take}, deals[{slug,take}], also[slug],
      new[[lead,line]], question
Names, meta lines, links and card images come from partnerships-data.json. Nothing is sent."""
import json, sys, os, html, urllib.parse as up
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = json.load(open(sys.argv[1]))
D = {x['slug']: x for x in json.load(open(f'{R}/partnerships-data.json'))}
NAVY, PANEL, TEAL, INK, SUB, LT = '#050d2a', '#0a1a4a', '#27a9bb', '#eaf4ff', '#b8d4ee', '#6fe0ee'
BADGE = 'https://static.wixstatic.com/media/5f6b28_feef4ac729204b4da66f9ddc13171315~mv2.png'
LOGO = 'https://static.wixstatic.com/media/5f6b28_91b4a5440c564893a22e3e9fea92b2e5~mv2.png'
FEED = 'https://www.gctechallies.com/partnerships'
e = lambda t: html.escape(t, quote=False)
CAMPAIGN = S.get('campaign', 'digest')
def tag(u, slot):
    """Add UTM tags so Microsoft Clarity / Wix Analytics can tell which email link brought a visitor."""
    return f'{u}?utm_source=newsletter&utm_medium=email&utm_campaign={CAMPAIGN}&utm_content={slot}'
PARTNER = 'https://www.gctechallies.com/find-a-partner'
EUS = 'https://www.gctechallies.com/build-eustack'

def txt(t, size=14, color=SUB, bold=False, pad='0 0 10px 0', extra=''):
    w = ' font-weight="bold"' if bold else ''
    return f'<mj-text font-size="{size}px" line-height="1.5" color="{color}"{w} padding="{pad}" {extra}>{t}</mj-text>'

def sec(inner, bg=NAVY, pad='14px 16px', border=''):
    b = f' border-left="{border}"' if border else ''
    return f'<mj-section background-color="{bg}" padding="{pad}"{b}><mj-column>{inner}</mj-column></mj-section>'

def button(href, label):
    return (f'<mj-button href="{href}" background-color="{TEAL}" color="{NAVY}" font-size="13px" font-weight="bold" '
            f'border-radius="6px" inner-padding="10px 18px" align="left" padding="0">{label}</mj-button>')

def eubtn(href, label):
    return (f'<mj-button href="{href}" background-color="#142250" color="#ffffff" font-size="13px" font-weight="bold" '
            f'border-radius="6px" inner-padding="10px 18px" align="left" padding="0">{label}</mj-button>')

def shares(u):
    q = up.quote(u, safe='')
    b = lambda bg, href, t: (f'<a href="{href}" style="display:inline-block;background:{bg};color:#ffffff;border-radius:6px;padding:4px 10px;'
                             f'font-weight:bold;font-size:11px;text-decoration:none;margin:0 6px 0 0">{t}</a>')
    return txt(f'<span style="color:#6f8fb4;font-size:12px;margin-right:8px">Share this deal</span>'
               + b('#0a66c2', f'https://www.linkedin.com/sharing/share-offsite/?url={q}', 'LinkedIn')
               + b('#000000', f'https://twitter.com/intent/tweet?url={q}', 'X')
               + b('#25883f', f'https://wa.me/?text={q}', 'WhatsApp'), 12, '#6f8fb4', pad='12px 0 0 0')

def badge(d):
    if not d.get('euTech'):
        return ''
    return f'<mj-image src="{BADGE}" href="{tag(EUS, 'badge')}" alt="Build EUStack" width="105px" align="left" padding="0 0 8px 0"></mj-image>'

def block(slug, heading=None, take='', image=False):
    d = D[slug]; u = d['shareUrl']
    title = heading or d['title']
    out = txt(e(f"{d['category']} · {d['region']} · {d['dealStage']}").upper(), 11, TEAL, True, '0 0 6px 0') + badge(d)
    out += txt(f'<a href="{tag(u, 'title')}" style="color:{INK};text-decoration:none">{e(title)}</a>', 18, INK, True, '0 0 6px 0')
    out += txt(e(take), pad='0 0 12px 0')
    if image:
        out += f'<mj-image src="{d["cardImageUrl"]}" alt="" padding="0 0 12px 0" border-radius="8px"></mj-image>'
    out += button(tag(u, 'button'), 'Read the full card' if image else 'See the card →') + shares(u)
    return sec(out, PANEL, '8px 16px')

CD = json.load(open(f'{R}/company-directory.json'))
def flag(iso):
    return ''.join(chr(0x1F1E6 + ord(c) - 97) for c in iso) if iso and len(iso) == 2 and iso != 'eu' else ('\U0001F1EA\U0001F1FA' if iso == 'eu' else '')

def feedcard(slug, take=''):
    """Static copy of the feed card (chips with flags, summary, badge row, buttons)."""
    d = D[slug]; u = d['shareUrl']
    chips = ''.join(f'<span style="display:inline-block;border:1px solid #d5dbe6;background:#f4f6fa;border-radius:8px;padding:5px 10px;margin:0 6px 6px 0;font-size:13px;color:#222">{flag(CD.get(c.strip(), {}).get("iso"))} {e(c.strip())}</span>' for c in d['companies'].split(','))
    eu = ('<span style="display:inline-block;background:#dbe5fb;color:#2b4a9a;border-radius:6px;padding:2px 8px;font-size:11px;font-weight:bold;float:right">EU</span>' if d.get('euTech') else '')
    bd = (f'<img src="{BADGE}" alt="Build EUStack" width="92" style="vertical-align:middle;margin-left:8px">' if d.get('euTech') else '')
    meta = (f'<span style="background:#ece3fb;color:#5b3aa8;border-radius:5px;padding:2px 8px;font-size:12px;font-weight:bold">{e(d["category"])}</span>{bd}'
            f'<span style="float:right;color:#555;font-size:13px">{d["announcedDate"]}</span>')
    html_ = (f'<div style="background:#ffffff;border-radius:10px;padding:18px;font-family:Helvetica,Arial,sans-serif;color:#111">{eu}'
             f'<div style="font-size:19px;font-weight:bold;line-height:1.3;margin-bottom:12px"><a href="{tag(u, 'card-title')}" style="color:#111;text-decoration:none">{e(d["title"])}</a></div>'
             f'<div>{chips}</div><div style="font-size:14px;line-height:1.6;color:#333;margin:8px 0 14px">{e(d["summary"])}</div>'
             f'<div style="overflow:hidden;margin-bottom:6px">{meta}</div>'
             f'<div style="font-size:12px;color:#666;margin-bottom:6px">{e(d["region"])} · <b>{e(d["dealStage"]).upper()}</b></div>'
             f'<div style="margin-top:12px"><a href="{tag(u, 'card-viewcard')}" style="display:inline-block;background:#6a35d0;color:#fff;border-radius:8px;padding:10px 16px;font-weight:bold;font-size:14px;text-decoration:none">View full deal ↗</a>'
             f' &nbsp;<a href="{d["sourceUrl"]}" style="color:#2750d8;font-size:14px">↗ {e(d["sourceName"])}</a></div>')
    def sect(title, lines):
        return (f'<div style="border-top:1px solid #e3e7ef;margin-top:14px;padding-top:10px"><div style="font-size:15px;font-weight:bold;margin-bottom:6px">{title}</div>'
                + ''.join(f'<div style="font-size:13.5px;line-height:1.55;color:#333;margin-bottom:5px">{l}</div>' for l in lines) + '</div>')
    sp = lambda k: [e(l) for l in (d.get(k) or '').split('\n') if l.strip()]
    sim = []
    for l in (d.get('similarDeals') or '').split('\n'):
        q = [x.strip() for x in l.split('|')]
        if len(q) >= 3:
            own = D.get(q[3]) if len(q) > 3 and q[3] else None
            if not own:
                continue  # email lists only similar deals that point to cards in our own feed
            sim.append(f'<a href="{own["shareUrl"] if own else q[2]}" style="color:#2750d8"><b>{e(q[0])}</b></a>: {e(q[1])}')
    html_ += sect('Revenue Implications', sp('revenueImplications')) \
        + sect('Who Can Replicate This Model', sp('whoCanReplicate')) + (sect('Similar Deals', sim) if sim else '')
    q = up.quote(u, safe='')
    btn = lambda bg, href, t: f'<a href="{href}" style="display:inline-block;background:{bg};color:#fff;border-radius:7px;padding:8px 14px;font-weight:bold;font-size:13px;text-decoration:none;margin:0 6px 6px 0">{t}</a>'
    html_ += ('<div style="border-top:1px dashed #cfd5e2;margin-top:16px;padding-top:12px">'
              + btn('#2563b8', f'https://www.linkedin.com/sharing/share-offsite/?url={q}', 'LinkedIn') + btn('#000', f'https://twitter.com/intent/tweet?url={q}', 'X')
              + btn('#2f7a4a', f'https://wa.me/?text={q}', 'WhatsApp') + '</div></div>')
    return html_

def label(t):
    return sec(txt(t, 12, TEAL, True, '0', 'letter-spacing="2px"'), NAVY, '18px 16px 6px')

total = len(D)
body = [sec(f'<mj-image src="{LOGO}" href="https://www.gctechallies.com" alt="GcTechAllies" width="220px" align="left" padding="0"></mj-image>' + txt(f"Partnership Digest · {e(S['date'])}", 13, SUB, pad='4px 0 0 0'), NAVY, '26px 16px 10px'),
        label('THIS EDITION'),
        sec(txt(e(S['headline']), 24, INK, True) + txt('Hi {{first_name}},', 15, INK) + ''.join(txt(e(p), 15) for p in S['intro']), NAVY, '4px 16px'),
        label('FEATURED DEAL'), sec('<mj-text padding="0">' + feedcard(S['featured']['slug']) + '</mj-text>', PANEL, '12px 16px')]
if S.get('new'):
    body += [label('NEW FEATURE'), sec(''.join(txt(f'<b style="color:#142250">{e(a)}</b> {e(b)}', 15, '#142250') for a, b in S['new']), '#27a9bb', '16px 16px', border='4px solid #eaf4ff')]
GAP = f'<mj-section background-color="{NAVY}" padding="0"><mj-column><mj-spacer height="22px"></mj-spacer><mj-divider border-color="#27a9bb" border-width="1px" padding="0 16px"></mj-divider><mj-spacer height="22px"></mj-spacer></mj-column></mj-section>'
deal_blocks = [(sec('<mj-text padding="0">' + feedcard(x['slug']) + '</mj-text>', PANEL, '8px 16px') if x.get('full')
                else block(x['slug'], take=x['take'], image=x.get('image', False))) for x in S['deals']]
body += [label('MORE HEAVYWEIGHTS' if any(x.get('image') for x in S['deals']) else 'ALSO ON THE FEED')]
for i, blk in enumerate(deal_blocks):
    body += [blk, GAP] if i < len(deal_blocks) - 1 else [blk]
if S.get('also'):
    links = ' · '.join(f'<a href="{D[s]["shareUrl"]}" style="color:{LT}">{e(D[s]["title"].split(" — ")[0])}</a>' for s in S['also'])
    body += [sec(txt(f'Also new: {links}'), NAVY)]
body += [sec(f'<mj-image src="{BADGE}" href="{tag(EUS, "block-badge")}" alt="Build EUStack" width="120px" align="left" padding="0 0 8px 0"></mj-image>'
             + txt('Build EUStack', 18, '#142250', True)
             + txt('Deals marked with the badge are built entirely by EU-headquartered companies. Build EUStack is also a network: a collaborative community that unites European tech companies, startups and professionals to drive innovation, advocate for smart regulation and strengthen Europe\'s global tech competitiveness.', 15, '#142250', pad='0 0 14px 0')
             + eubtn(tag(EUS, 'manifesto'), 'Read the manifesto') + '<mj-spacer height="10px"></mj-spacer>' + eubtn(tag(EUS, 'join'), 'Join the Founding Circle'), '#ffffff', '22px 16px', border='4px solid #27a9bb')]
body += [label('ONE QUESTION FOR YOU'), sec(txt(e(S['question']), 16, INK) + txt('Reply to this email and tell us.'), NAVY, '4px 16px')]
MAIL = 'gianluca@gctechallies.com'
def mailto(subj, body=''):
    return 'mailto:' + (MAIL if subj else '') + '?subject=' + up.quote(subj or S['headline']) + ('&body=' + up.quote(body) if body else '')
def cta(title, line, href, label_):
    return sec(txt(title, 15, INK, True, '0 0 2px 0') + txt(line, 13, SUB, pad='0 0 8px 0') + button(href, label_), NAVY, '8px 16px')
def vote(slot, label_):
    return f'<a href="{tag(FEED, slot)}" style="display:inline-block;border:1px solid #27a9bb;color:#eaf4ff;border-radius:6px;padding:6px 12px;font-size:13px;font-weight:bold;text-decoration:none;margin:0 6px 6px 0">{label_}</a>'
fwd = ('mailto:?subject=' + up.quote('Partnership Digest from GcTechAllies') + '&body=' + up.quote('Worth a look, the latest tech partnerships in one place: ' + tag(FEED, 'forward')))
body += [label('WHAT NEXT'),
         cta('Forward this digest', 'Know someone who works on partnerships? Pass it on.', fwd, 'Forward to a colleague'),
         cta('Find me a partner', 'Tell us who you would like to partner with. We introduce you only if both sides say yes.', tag(PARTNER, 'find-partner'), 'Find me a partner'),
         cta('Suggest a deal', 'Spotted a partnership we missed? Send it over and we will look at it for the next edition.', mailto('Deal suggestion'), 'Suggest a deal'),
         cta('Talk partnership strategy', 'A free intro meeting to see where an alliance could open your next market.', tag('https://www.gctechallies.com/booking-calendar/free-advisory-intro-meeting', 'book-call'), 'Talk partnership strategy'),
         sec(txt('Pick the theme for the next edition', 15, INK, True, '0 0 6px 0') + txt(vote('vote-energy', 'More energy deals') + vote('vote-ai', 'More AI deals') + vote('vote-fintech', 'More fintech deals'), 13, SUB, pad='0'), NAVY, '8px 16px')]
body += [
         sec(txt(f'All {total} deals live in one place. Filter by region, industry, stage or date.', 15, INK) + button(FEED, f'Explore all {total} deals'), NAVY, '18px 16px'),
         sec(f'<mj-image src="{LOGO}" href="https://www.gctechallies.com" alt="GcTechAllies" width="220px" padding="0 0 8px 0"></mj-image>'
             + txt(f'The global catalyst for tech alliances · <a href="{FEED}" style="color:{LT}">Subscribe</a> · '
                   f'<a href="https://www.linkedin.com/company/gc-tech-allies/" style="color:{LT}">Follow on LinkedIn</a>', 12, '#6f8fb4', extra='align="center"'), NAVY, '26px 16px')]
doc = (f'<mjml><mj-head><mj-preview>{e(S["preheader"])}</mj-preview><mj-attributes><mj-all font-family="Helvetica, Arial, sans-serif"></mj-all></mj-attributes></mj-head>'
       f'<mj-body background-color="{NAVY}" width="600px">{"".join(body)}</mj-body></mjml>')
open(sys.argv[2], 'w').write(doc)
print('deals', 1 + len(S['deals']) + len(S.get('also', [])), 'bytes', len(doc))
