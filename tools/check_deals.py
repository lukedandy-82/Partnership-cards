"""Pre-preview checks for the partnership digest.

Usage:
  python3 tools/check_deals.py [cards.json ...]

Checks every card spec passed in (lists of {"slug", "card", "cms"}) and the
live feed data in partnerships-data.json. Exits 1 if any hard rule fails.

Hard rules (FAIL):
  - What Each Gets has one column per company chip
  - Key People has one entry per company chip
  - Stage is one of the seven feed stages
  - Metrics: 2-4 items
Feed rules (WARN):
  - Every feed deal has a card image (cardImageUrl)
  - Similar Deals that point to our own cards are in the same industry,
    or are labelled "Same approach"
  - All-EU deals carry the Build EUStack flag (euTech)
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
STAGES = {"Letter of Intent", "MoU", "Signed", "Launched", "Expanded", "Acquisition", "Regulatory approval"}
EU = {"at","be","bg","hr","cy","cz","dk","ee","fi","fr","de","gr","hu","ie","it","lv","lt","lu","mt","nl","pl","pt","ro","sk","si","es","se"}

fails, warns = [], []

def check_card(slug, c):
    n = len(c["companies"])
    if len(c.get("gets", [])) != n:
        fails.append(f"{slug}: What Each Gets has {len(c.get('gets', []))} columns for {n} company chips")
    if len(c.get("people", [])) != n:
        fails.append(f"{slug}: Key People has {len(c.get('people', []))} entries for {n} company chips")
    if c.get("stage") not in STAGES:
        fails.append(f"{slug}: stage '{c.get('stage')}' is not a feed stage")
    if not 2 <= len(c.get("metrics", [])) <= 4:
        fails.append(f"{slug}: {len(c.get('metrics', []))} metrics (expected 2-4)")
    isos = {x.get("iso") for x in c["companies"]}
    return isos

feed = json.load(open(os.path.join(ROOT, "partnerships-data.json")))
by_slug = {d["slug"]: d for d in feed}

for path in sys.argv[1:]:
    for d in json.load(open(path)):
        isos = check_card(d["slug"], d["card"])
        cms = d.get("cms") or {}
        if isos and isos <= EU and cms and not cms.get("euTech"):
            warns.append(f"{d['slug']}: all companies are EU-based but euTech is false")
        for line in (cms.get("similarDeals") or "").splitlines():
            parts = [p.strip() for p in line.split("|")]
            if len(parts) >= 5 and parts[3] in by_slug and not parts[4].lower().startswith("same approach"):
                if by_slug[parts[3]].get("industry") != cms.get("industry"):
                    warns.append(f"{d['slug']}: similar deal {parts[3]} is in {by_slug[parts[3]].get('industry')}, not {cms.get('industry')}")

missing = [d["slug"] for d in feed if not d.get("cardImageUrl")]
for s in missing:
    warns.append(f"feed: {s} has no card image")

for f in fails: print("FAIL", f)
for w in warns: print("WARN", w)
print(f"\n{len(fails)} failures, {len(warns)} warnings")
sys.exit(1 if fails else 0)
