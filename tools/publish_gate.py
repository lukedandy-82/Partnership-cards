#!/usr/bin/env python3
"""Publish gate: used by sync_partnerships.py before anything reaches the public feed (set 28 December 2026).

Only links that are NEW since the last publish are tested: every link of a new deal, and the added or changed
links of an edited deal. So old broken links never block a publish.
  * dead link on a new deal    -> the deal stays off the feed until the link is fixed in the CMS
  * dead link on an edited deal -> the feed keeps the last published version of that deal
Dead = 404/410 confirmed twice while a full page load also fails, or a domain that does not exist. Bot blocks, time-outs and
'not found' on a site's home page (usually a bot block, e.g. nxp.com) are never treated as dead."""
import concurrent.futures as cf
import re
import time
import urllib.error
import urllib.parse
import urllib.request

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36",
      "Accept": "text/html,application/xhtml+xml,*/*;q=0.8", "Accept-Language": "en-GB,en;q=0.9"}
GONE = (404, 410, "domain does not exist")


def is_home(u):
    p = urllib.parse.urlparse(u)
    return p.path in ("", "/") and not p.query


def fetch(u, method):
    """-> HTTP status, or an error text"""
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers=UA, method=method), timeout=20) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception as e:
        return "domain does not exist" if re.search(r"Name or service not known|No address associated", str(e)) else str(e)[:60] or "error"


def probe(u, tries=2, wait=3):
    """-> ('ok' | 'dead' | 'unverified', detail)"""
    for n in range(tries):
        got = fetch(u, "GET")
        if isinstance(got, int) and got < 400:
            return "ok", got
        if got not in GONE and isinstance(got, int):     # e.g. 403 to a full load, but the server may still answer 'gone' to HEAD (globenewswire.com)
            head = fetch(u, "HEAD")
            got = head if head in GONE else got
        if got not in GONE or is_home(u) and isinstance(got, int):
            return "unverified", got
        if n + 1 < tries:
            time.sleep(wait)
    return "dead", got


def links(deal, directory):
    """-> {url: where it appears}, {slug: where it appears}"""
    urls, cards = {}, {}
    if deal.get("sourceUrl"):
        urls[deal["sourceUrl"].strip()] = "source"
    for c in (x.strip() for x in (deal.get("companies") or "").split(",")):
        site = (directory.get(c) or {}).get("site")
        if site:
            urls.setdefault("https://" + re.sub(r"^https?://", "", site), f"company chip {c}")
    for ln in (deal.get("similarDeals") or "").split("\n"):
        p = [x.strip() for x in ln.split("|")] + [""] * 4
        if p[3]:
            cards[p[3]] = f"similar deal {p[0]}"
        elif p[2]:
            urls.setdefault(p[2], f"similar deal {p[0]}")
    return urls, cards


def gate(deals, published, directory, probe=probe):
    """-> (deals to publish, held) where held = [(deal, kept_old_version, [reasons])]"""
    by_slug = {d["slug"]: d for d in published}
    by_title = {d["title"]: d for d in published}
    todo = []
    for i, d in enumerate(deals):
        old = by_slug.get(d["slug"]) or by_title.get(d["title"])
        if old == d:
            continue
        u, c = links(d, directory)
        ou, oc = links(old, directory) if old else ({}, {})
        todo.append((i, old, {k: v for k, v in u.items() if k not in ou}, {k: v for k, v in c.items() if k not in oc}))
    want = sorted({u for t in todo for u in t[2]})
    with cf.ThreadPoolExecutor(8) as ex:
        status = dict(zip(want, ex.map(probe, want)))
    for u, (s, det) in status.items():
        print(f"Publish gate: {s} {det} {u}")
    held = {}
    for i, old, u, _ in todo:
        bad = [f"{where}: {x} ({status[x][1]})" for x, where in u.items() if status[x][0] == "dead"]
        if bad:
            held[i] = (old, bad)
    while True:     # a card link to a deal that is itself held back would be broken too
        out = [(held[i][0] if i in held else d) for i, d in enumerate(deals)]
        live = {d["slug"] for d in out if d}
        more = {i: (old, [f"{where}: card {s} is not on the feed" for s, where in c.items() if s not in live])
                for i, old, _, c in todo if i not in held and any(s not in live for s in c)}
        if not more:
            break
        held.update(more)
    print(f"Publish gate: {len(todo)} new or edited deals, {len(want)} new links tested, {len(held)} held back")
    return [d for d in out if d], [(deals[i], bool(old), why) for i, (old, why) in held.items()]
