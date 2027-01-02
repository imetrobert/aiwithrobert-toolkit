#!/usr/bin/env python3
"""
check_toolkit.py — catches the mistakes that would silently break the toolkit.

Run:  python3 scripts/check_toolkit.py
Checks: (1) the script inside index.html has valid JavaScript (needs node); (2) every migration that creates a table also has
explicit Data API grants; (3) the Business prices in FX_PRICE and the booking link equal what the Business website publishes
(llms.txt and js/feascheck.js; skipped with a note if the site cannot be reached). Prints OK or the exact problem; exit code 1 on failure.
"""
import re
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
html = (ROOT / "index.html").read_text(encoding="utf-8")
bad, notes = [], []

# 1. JavaScript syntax
# the app is the one top-level <script> on its own line; "</script>" also appears inside JS strings, so use the line positions
_l = html.split("\n")
_a = next(i for i, x in enumerate(_l) if x.strip() == "<script>")
_b = max(i for i, x in enumerate(_l) if x.strip() == "</script>")
body = "\n".join(_l[_a + 1:_b])
with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as f:
    f.write(body)
r = subprocess.run(["node", "--check", f.name], capture_output=True, text=True)
if r.returncode:
    bad.append("index.html script has a JavaScript syntax error:\n" + r.stderr.strip()[:600])

# 2. migrations carry grants
for p in sorted((ROOT / "migration").glob("*.sql")):
    t = p.read_text(encoding="utf-8").lower()
    if "create table" in t and "grant" not in t:
        bad.append(f"{p.name}: creates a table but has no explicit Data API grants (Supabase no longer grants new tables automatically)")

# 3. prices and booking link match the website
def fetch(url):
    return urllib.request.urlopen(url, timeout=30).read().decode("utf-8")

try:
    llms = fetch("https://biz.aiwithrobert.com/llms.txt")
    feas = fetch("https://biz.aiwithrobert.com/js/feascheck.js")
    fx = re.search(r"const FX_PRICE = \{([^}]*)\}", html).group(1)
    for k, v in re.findall(r"(\w+):\s*([\d.]+)", fx):
        if k in ("assessSmallMax", "trainingIncluded", "bundleOff"):
            continue
        n = int(float(v))
        if f"${n:,}" not in llms and f"${n}" not in llms:
            bad.append(f"FX_PRICE.{k} = {n} is not in the Business website's pricing text (llms.txt)")
    m = re.search(r'BOOKING_URL = "([^"]+)"', html)
    if m and m.group(1) not in feas:
        bad.append("BOOKING_URL in the toolkit differs from BOOKING in the Business site's js/feascheck.js")
except Exception as e:
    notes.append(f"price/booking comparison skipped (site not reachable: {e})")

# 4. the shared pipeline: two accounts, one list of sessions (2027-01-02)
# The read must not filter by account (the table's policy decides what the account may see), and a save must be routed
# to the row that owns the session. The two small functions that decide it are marked in index.html so they can be
# tested here without a browser.
_m = re.search(r"/\* test:cloud-plan start \*/(.*?)/\* test:cloud-plan end \*/", body, re.S)
if not _m:
    bad.append("index.html: the cloud-plan functions marked test:cloud-plan are missing")
else:
    _t = """
const eq = (got, want, m) => { if (JSON.stringify(got) !== JSON.stringify(want)) { console.error('FAIL ' + m + ': ' + JSON.stringify(got)); process.exit(1); } };
const me = 'me-uid', other = 'other-uid';
const p = cloudWritePlan([{ id: 'a', owner: me }, { id: 'b', owner: other }, { id: 'c' }], me);
eq(p.mine.map(x => x.id), ['a', 'c'], 'my own and unowned sessions go through the upsert');
eq(p.other.map(x => x.id), ['b'], "another account's session is updated where it lives");
eq(cloudWritePlan([{ id: 'b', owner: other }], '').mine.length, 1, "with no account id nothing is treated as another account's");
eq(newestPerId([{ id: 'x', updated: 2 }, { id: 'x', updated: 5 }, { id: 'y', updated: 1 }]).x.updated, 5, 'the newest copy of a session wins');
eq(Object.keys(newestPerId([{ id: 'x', updated: 2 }, { id: 'x', updated: 5 }, { id: 'y', updated: 1 }])).length, 2, 'one entry per session id');
"""
    with tempfile.NamedTemporaryFile("w", suffix=".mjs", delete=False, encoding="utf-8") as f:
        f.write(_m.group(1) + _t)
    r = subprocess.run(["node", f.name], capture_output=True, text=True)
    if r.returncode:
        bad.append("the shared-pipeline functions are wrong: " + (r.stderr.strip() or r.stdout.strip())[:600])
    if re.search(r"toolkit_sessions\?select=[^\"']*user_id=eq\.", body):
        bad.append("index.html: the sessions read still filters by user_id, so an admin never sees the other account's sessions")
    if "Cloud.remove(id, r && r.owner)" not in body:
        bad.append("index.html: Store.remove must delete the row that owns the session, not always the signed-in account's")

if bad:
    print("PROBLEMS:\n - " + "\n - ".join(bad))
    sys.exit(1)
print("OK: script syntax valid, migrations have grants, shared sessions routed to their owner" + ("" if notes else ", prices and booking link match the website"))
for n in notes:
    print("note:", n)
