#!/usr/bin/env python3
"""
Syncs the Wix CMS `partnerships-feed` collection into:
  1. partnerships-data.json   - read by the live feed and the ticker
  2. share/<slug>.html        - one small landing page per deal, with Open Graph / Twitter
                                tags so a shared link unfurls with the deal's card image

Requires two environment variables (GitHub Actions secrets):
  WIX_API_KEY  - API key generated at https://manage.wix.com/account/api-keys
  WIX_SITE_ID  - 2943c483-2e95-4e71-b9f0-fd32698a7934 (GcTechAllies site)

Notes
  * Wix rejects `sort` together with a cursor, so pages are fetched without sort and sorted here.
  * Writes GITHUB_OUTPUT changed=true/false so the workflow can skip an empty commit.
"""

import html
import json
import os
import re
import sys
import unicodedata
import urllib.request
import urllib.error

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools"))
from publish_gate import gate  # noqa: E402

WIX_API_KEY = os.environ["WIX_API_KEY"]
WIX_SITE_ID = os.environ["WIX_SITE_ID"]
COLLECTION_ID = "partnerships-feed"
OUTPUT_DIR = os.environ.get("OUTPUT_DIR") or os.path.dirname(os.path.abspath(__file__))
OUTPUT_PATH = os.path.join(OUTPUT_DIR, "partnerships-data.json")
SHARE_DIR = os.path.join(OUTPUT_DIR, "share")
QUERY_URL = "https://www.wixapis.com/wix-data/v2/items/query"
PAGES_BASE = "https://lukedandy-82.github.io/Partnership-cards/"
SITE_URL = "https://www.gctechallies.com/partnerships"
DEAL_BASE = "https://www.gctechallies.com/deal/"  # Wix dynamic item page (one per CMS item)

FIELDS = [
    "title", "companies", "summary", "category", "region",
    "macroRegion", "announcedDate", "sourceUrl", "sourceName", "euTech",
    "cardImageUrl", "revenueImplications", "whoIsImpacted", "whoCanReplicate", "dealStage", "similarDeals", "industry", "segment", "dealModel",
]


def wix_request(body):
    req = urllib.request.Request(
        QUERY_URL,
        data=json.dumps(body).encode("utf-8"),
        method="POST",
        headers={
            "Authorization": WIX_API_KEY,
            "wix-site-id": WIX_SITE_ID,
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        print(f"Wix API error {e.code}: {e.read().decode('utf-8')}", file=sys.stderr)
        raise


def fetch_all_items():
    items, cursor = [], None
    while True:
        paging = {"limit": 100}
        if cursor:
            paging["cursor"] = cursor
        data = wix_request({"dataCollectionId": COLLECTION_ID, "query": {"cursorPaging": paging}})
        batch = data.get("dataItems", data.get("items", []))
        items.extend(batch)
        cursor = data.get("pagingMetadata", {}).get("cursors", {}).get("next")
        if not cursor or not batch:
            break
    return items


def slugify(text):
    # Must match slugify() in partnership-feed.html
    t = unicodedata.normalize("NFD", text or "")
    t = "".join(c for c in t if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def share_page(d):
    title = html.escape(d["title"], quote=True)
    desc = d.get("summary", "")
    if len(desc) > 200:
        desc = re.sub(r"\s+\S*$", "", desc[:197]) + "..."
    desc = html.escape(desc, quote=True)
    url = html.escape(d["shareUrl"], quote=True)
    img = d.get("cardImageUrl") or ""
    img = html.escape(img, quote=True) if img.startswith("https://") else ""
    src = d.get("sourceUrl") or ""
    src_html = (f'<a class="b2" href="{html.escape(src, quote=True)}" target="_blank" rel="noopener">Read the source &#8599;</a>'
                if src.startswith(("https://", "http://")) else "")
    og_img = (f'<meta property="og:image" content="{img}"><meta name="twitter:image" content="{img}">' if img else "")
    card = f'<img class="card" src="{img}" alt="{title}">' if img else f"<h1>{title}</h1>"
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} | GcTechAllies</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="article"><meta property="og:site_name" content="GcTechAllies Partnership Digest">
<meta property="og:title" content="{title}"><meta property="og:description" content="{desc}"><meta property="og:url" content="{url}">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{title}"><meta name="twitter:description" content="{desc}">
{og_img}
<style>body{{margin:0;background:#050d28;color:#f2f8ff;font-family:Helvetica,Arial,sans-serif;text-align:center}}
.w{{max-width:760px;margin:0 auto;padding:24px 16px 40px}}.card{{width:100%;height:auto;border-radius:12px;box-shadow:0 8px 30px rgba(0,0,0,.5)}}
p{{color:#b8d4ee;line-height:1.6}}.b{{display:inline-block;margin:6px;padding:11px 20px;border-radius:8px;background:#27a9bb;color:#050d28;font-weight:700;text-decoration:none}}
.b2{{display:inline-block;margin:6px;padding:10px 18px;border-radius:8px;border:1px solid #27a9bb;color:#5bcfde;text-decoration:none}}</style></head>
<body><div class="w">{card}<p>{desc}</p>
<a class="b" href="{SITE_URL}">See all partnerships &rarr;</a>{src_html}</div></body></html>
"""


def main():
    raw_items = fetch_all_items()
    print(f"Fetched {len(raw_items)} items from Wix CMS collection '{COLLECTION_ID}'")

    deals = []
    for item in raw_items:
        d = item.get("data", {})
        deal = {field: d.get(field, "" if field != "euTech" else False) for field in FIELDS}
        deal["_link"] = d.get("link-partnerships-feed-title") or ""   # Wix dynamic page path; keeps share URLs stable when companies are edited
        deals.append(deal)

    # Stage: cluster the CMS word into the five names in stage-convention.json so the card label equals the filter button.
    try:
        with open(os.path.join(OUTPUT_DIR, "stage-convention.json"), encoding="utf-8") as f:
            _sc = json.load(f)
    except (OSError, ValueError):
        _sc = {}
    stage_map, stage_order = _sc.get("map", {}), _sc.get("order", [])
    for d in deals:
        w = (d.get("dealStage") or "").strip()
        d["dealStage"] = w if w in stage_order else stage_map.get(w, w)

    # De-dupe by title (defensive) and sort newest first
    seen = {}
    for d in deals:
        seen[d["title"]] = d
    deals = sorted(seen.values(), key=lambda d: (d["announcedDate"], d["title"]), reverse=True)

    # Share slug + URL (slug must match slugOf() in partnership-feed.html)
    used = set()
    for d in deals:
        slug = slugify(f'{d.get("companies") or d["title"]} {d.get("announcedDate", "")}')
        _lk = d.pop("_link", "")
        if _lk.startswith("/deal/") and len(_lk) > 6:
            slug = _lk[len("/deal/"):].strip("/")
        base, n = slug, 2
        while slug in used:
            slug = f"{base}-{n}"
            n += 1
        used.add(slug)
        d["slug"] = slug
        d["shareUrl"] = f"{DEAL_BASE}{slug}"

    # Publish gate: a new or edited deal with a dead new link does not reach the feed (tools/publish_gate.py).
    def _load(path, empty):
        try:
            with open(path, encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError):
            return empty
    deals, held = gate(deals, _load(OUTPUT_PATH, []), _load(os.path.join(OUTPUT_DIR, "company-directory.json"), {}))
    deals.sort(key=lambda d: (d["announcedDate"], d["title"]), reverse=True)

    # Gap report: deals whose CMS item has no card image or no insight text, so a missing
    # link is caught at the next sync instead of weeks later (MISSING_CARDS.md).
    no_img = [d for d in deals if not d.get("cardImageUrl")]
    no_ins = [d for d in deals if not (d.get("revenueImplications") and d.get("whoIsImpacted") and d.get("whoCanReplicate"))]
    lines = ["# Feed gaps (auto-generated by sync)", "",
             f"{len(deals)} deals. {len(no_img)} without a card image link (View full deal hidden), "
             f"{len(no_ins)} without the three insight sections.", "",
             "## Held back: dead link (fix it in the CMS, the next sync publishes it)", ""]
    lines += [f"- {d['announcedDate']} | {d['companies'] or d['title']} | {'last published version kept' if old else 'not on the feed'} | "
              + "; ".join(why) for d, old, why in held] or ["- none"]
    lines += ["",
             "## No card image link", ""]
    lines += [f"- {d['announcedDate']} | {d['companies'] or d['title']}" for d in no_img]
    lines += ["", "## No insight sections (last 90 days only)", ""]
    recent = sorted(d["announcedDate"] for d in deals)[-1] if deals else ""
    from datetime import date, timedelta
    try:
        cutoff = (date.fromisoformat(recent) - timedelta(days=90)).isoformat()
    except ValueError:
        cutoff = ""
    lines += [f"- {d['announcedDate']} | {d['companies'] or d['title']}" for d in no_ins if d["announcedDate"] >= cutoff]
    # Company directory gaps: every company on a card needs a website and HQ country in
    # company-directory.json, otherwise its chip has no flag/link and the countries row is short.
    try:
        with open(os.path.join(OUTPUT_DIR, "company-directory.json"), encoding="utf-8") as f:
            directory = json.load(f)
    except (OSError, ValueError):
        directory = {}
    names = []
    for d in deals:
        for c in (x.strip() for x in (d.get("companies") or "").split(",")):
            if c and c not in names:
                names.append(c)
    lines += ["", "## dealStage values not in stage-convention.json (invisible to the stage filter)", ""]
    lines += [f"- {d['announcedDate']} | {d['companies']} | \"{d['dealStage']}\"" for d in deals
              if d.get("dealStage") and d["dealStage"] not in stage_order]
    # Replicator pre-check: a company named in 'Who Can Replicate' that already has a researched tie in
    # company-directory.json must be re-checked before it stays on the card.
    lines += ["", "## Replicators with known ties (re-check before publishing)", ""]
    for d in deals:
        for ln in re.split(r"\n", d.get("whoCanReplicate") or ""):
            for cname, info in directory.items():
                ties = info.get("ties") or []
                if ties and re.match(r"\s*" + re.escape(cname) + r"\b", ln):
                    desc = "; ".join(f"{t['with']} ({t['verdict']}): {t['what']}" for t in ties)
                    lines.append(f"- {d['announcedDate']} | {d['companies']} | {cname} -> {desc}")
    lines += ["", "## Deals without similarDeals (recent 90 days)", ""]
    lines += [f"- {d['announcedDate']} | {d['companies'] or d['title']}" for d in deals
              if not (d.get("similarDeals") or "").strip() and d["announcedDate"] >= cutoff]
    lines += ["", "## Companies missing from company-directory.json", ""]
    lines += [f"- {c}" for c in names if c not in directory]
    lines += ["", "## Companies without an HQ country (no flag)", ""]
    lines += [f"- {c}" for c in names if c in directory and not directory[c].get("iso")]
    lines += ["", "## Companies without a website (chip not clickable)", ""]
    lines += [f"- {c}" for c in names if c in directory and not directory[c].get("site")]
    report = "\n".join(lines) + "\n"
    report_path = os.path.join(OUTPUT_DIR, "MISSING_CARDS.md")
    report_changed = not os.path.exists(report_path) or open(report_path, encoding="utf-8").read() != report
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(report)

    new_content = json.dumps(deals, indent=2, ensure_ascii=False)

    old_content = ""
    if os.path.exists(OUTPUT_PATH):
        with open(OUTPUT_PATH, "r", encoding="utf-8") as f:
            old_content = f.read()

    gh_output = os.environ.get("GITHUB_OUTPUT")
    changed = new_content.strip() != old_content.strip() or report_changed

    os.makedirs(SHARE_DIR, exist_ok=True)
    for d in deals:
        path = os.path.join(SHARE_DIR, d["slug"] + ".html")
        page = share_page(d)
        if not os.path.exists(path) or open(path, encoding="utf-8").read() != page:
            with open(path, "w", encoding="utf-8") as f:
                f.write(page)
            changed = True

    if not changed:
        print("No changes - partnerships-data.json and share pages are already up to date.")
    else:
        with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
            f.write(new_content + "\n")
        print(f"Updated partnerships-data.json - {len(deals)} total deals, {len(deals)} share pages.")

    if gh_output:
        with open(gh_output, "a") as f:
            f.write(f"changed={'true' if changed else 'false'}\n")
            f.write(f"held={len(held)}\n")


if __name__ == "__main__":
    main()
