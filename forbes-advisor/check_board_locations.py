#!/usr/bin/env python3
"""Data-quality checks on a public Rippling job board, run as a pipeline would run them.

1. Location filing: asks the board API which postings it files under each country/state,
   and flags a place name (e.g. "Ontario") that is filed under two different countries.
2. Labels: titles with leading/trailing/double spaces; one place spelled several ways.
3. Duplicates: the same title in the same location under different job ids.

Usage:  python3 check_board_locations.py forbes-advisor      (exit 1 if a location is misfiled)
        python3 check_board_locations.py --test
Standard library only; a handful of GET requests, one at a time.
Independent sample by Kanishk Thakar, not affiliated with Forbes Advisor.
"""
import collections, json, re, sys, time, urllib.request

API = "https://ats.rippling.com/api/v2/board/%s/jobs?page=0&pageSize=100%s"
FILTERS = [("US", "CA"), ("CA", "ON"), ("US", ""), ("CA", ""), ("GB", ""), ("IL", ""), ("IN", "")]


def get(slug, q=""):
    req = urllib.request.Request(API % (slug, q), headers={"User-Agent": "board-dq-check/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)["items"]


def place(label):
    """'Remote (Mumbai, IN)' -> 'mumbai'; 'Ontario,  Canada' -> 'ontario'."""
    label = re.sub(r"^remote\s*\(|\)$", "", label.strip(), flags=re.I)
    return re.sub(r"\s+", " ", label.split(",")[0]).strip().lower()


def misfiled(filed):
    """filed: {(country, state): [location labels]} -> places filed under more than one country."""
    where = collections.defaultdict(set)
    for (country, state), labels in filed.items():
        if not state:
            continue
        for lab in labels:
            where[place(lab)].add((country, state))
    return {p: sorted(s) for p, s in where.items() if len({c for c, _ in s}) > 1}


def label_issues(items):
    out, seen = [], set()
    for j in items:
        if j["id"] in seen:
            continue
        seen.add(j["id"])
        if j["name"] != j["name"].strip() or "  " in j["name"]:
            out.append(("title spacing", repr(j["name"])))
    spell = collections.defaultdict(set)
    for j in items:
        for l in j["locations"]:
            spell[place(l["name"])].add(l["name"])
    for p, names in sorted(spell.items()):
        if len(names) > 1:
            out.append(("one place, %d labels" % len(names), " | ".join(sorted(map(repr, names)))))
    groups = collections.defaultdict(set)
    for j in items:
        for l in j["locations"]:
            groups[(re.sub(r"\s+", " ", j["name"]).strip(), l["name"])].add(j["id"])
    for (t, l), ids in sorted(groups.items()):
        if len(ids) > 1:
            out.append(("%d postings, same title and place" % len(ids), "%s @ %s" % (t, l)))
    return out


def run(slug):
    items = get(slug)
    filed = {}
    for c, s in FILTERS:
        q = "&country=%s" % c + ("&state=%s" % s if s else "")
        filed[(c, s)] = [l["name"] for j in get(slug, q) for l in j["locations"]]
        time.sleep(1)
    bad = misfiled(filed)
    print("postings: %d rows, %d job ids" % (len(items), len({j['id'] for j in items})))
    for p, where in bad.items():
        print("MISFILED  %-10s filed under %s" % (p, ", ".join("%s/%s" % w for w in where)))
        for (c, s), labels in filed.items():
            if (c, s) in where:
                print("          %s/%s: %s" % (c, s, sorted(set(l for l in labels if place(l) == p))))
    for kind, detail in label_issues(items):
        print("LABEL     %-32s %s" % (kind, detail))
    print("misfiled places: %d" % len(bad))
    return 1 if bad else 0


def selftest():
    filed_today = {("US", "CA"): ["Ontario, CA", "Ontario, CA"],
                   ("CA", "ON"): ["Ontario, Canada", "Ontario,  Canada", "Ontario, Canada"],
                   ("US", ""): ["Wilmington, DE", "Ontario, CA"]}
    filed_fixed = {("US", "CA"): [], ("CA", "ON"): ["Ontario, Canada"] * 6}
    items = [
        {"id": "a", "name": " Business Analytics Manager (Remote)", "locations": [{"name": "Ontario, Canada"}]},
        {"id": "b", "name": "SEM Strategist (Remote)", "locations": [{"name": "Tel Aviv-Yafo, Israel"}]},
        {"id": "c", "name": "SEM Strategist (Remote)", "locations": [{"name": "Tel Aviv-Yafo, Israel"}]},
        {"id": "d", "name": "Data Engineer - L2 ", "locations": [{"name": "Remote (Mumbai, India)"}]},
        {"id": "e", "name": "Data Engineer L3", "locations": [{"name": "Remote (Mumbai, IN)"}]},
    ]
    li = label_issues(items)
    cases = [
        ("Ontario filed under US/CA and CA/ON is flagged", "ontario" in misfiled(filed_today)),
        ("country-only filters are ignored", misfiled({("US", ""): ["Ontario, CA"], ("CA", ""): ["Ontario, Canada"]}) == {}),
        ("fixed filing passes", misfiled(filed_fixed) == {}),
        ("place() strips Remote(...) and spacing", place("Remote (Mumbai, IN)") == "mumbai" and place("Ontario,  Canada") == "ontario"),
        ("leading/trailing spaces in titles are flagged", sum(1 for k, _ in li if k == "title spacing") == 2),
        ("Mumbai spelled two ways is flagged", any(k.startswith("one place") and "Mumbai" in d for k, d in li)),
        ("same title and place, two ids is flagged", any(k.startswith("2 postings") for k, _ in li)),
    ]
    fails = 0
    for name, ok in cases:
        print(("pass  " if ok else "FAIL  ") + name)
        fails += not ok
    print("pass %d, fail %d" % (len(cases) - fails, fails))
    return 1 if fails else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        sys.exit(selftest())
    sys.exit(run(sys.argv[1] if len(sys.argv) > 1 else "forbes-advisor"))
