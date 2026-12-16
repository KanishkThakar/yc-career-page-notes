#!/usr/bin/env python3
"""Check the data behind avanacompanies.com's Commercial Loan Rates page.
Reads the same two public JSON endpoints the page itself calls (2 GET requests).
  python3 check_rates_page.py          # live check
  python3 check_rates_page.py --test   # fixture tests
Checks:
  1. the "Indices as of <date>" header gets a date (the page uses the first sorted
     index, 5-year CMT, and its releaseDate);
  2. every rate row obeys interestRate = max(indexRate + spreadOverCmt, rateFloor);
  3. index observations are not older than 5 days."""
import json, sys, urllib.request, datetime as dt

API = "https://public-api.avanacapital.com/api/public/v1"
HIDDEN = {"1-month sofr", "3-month sofr"}

def get(path):
    req = urllib.request.Request(API + path, headers={"User-Agent": "rates-page-check/1.0"})
    return json.load(urllib.request.urlopen(req, timeout=30))

def header_index(indexes):
    """Mirror of the page's sortIndexes(): hidden SOFR rows removed, 5-year CMT first."""
    shown = [r for r in indexes if r["indexName"].lower() not in HIDDEN]
    five = [r for r in shown if r["indexName"].lower() == "5-year cmt"]
    return (five or shown or [None])[0]

def check(indexes, rates, today):
    probs = []
    first = header_index(indexes)
    if first is None:
        probs.append("FAIL no indices returned")
    elif not first.get("releaseDate"):
        probs.append(f"FAIL header 'Indices as of' is blank: {first['indexName']} has releaseDate=null "
                     f"(observationDate {first.get('observationDate')})")
    for r in indexes:
        d = r.get("observationDate")
        if d and (today - dt.date.fromisoformat(d)).days > 5:
            probs.append(f"FAIL {r['indexName']} observation {d} is stale")
    for r in rates:
        want = round(max(r["indexRate"] + r["spreadOverCmt"], r["rateFloor"]), 2)
        if abs(want - r["interestRate"]) > 0.001:
            probs.append(f"FAIL {r['propertyType']}: rate {r['interestRate']} != max({r['indexRate']}+{r['spreadOverCmt']}, floor {r['rateFloor']}) = {want}")
    return probs

def test():
    today = dt.date(2026, 12, 16)
    ix = lambda name, rel, obs="2026-12-14": {"indexName": name, "releaseDate": rel, "observationDate": obs}
    row = lambda i, s, f, r: {"propertyType": "T", "indexRate": i, "spreadOverCmt": s, "rateFloor": f, "interestRate": r}
    cases = [
        ("header blank when 5-year CMT has no releaseDate", [ix("WSJ Prime", "2026-12-15"), ix("5-year CMT", None)], [], 1),
        ("header fine when 5-year CMT has a releaseDate", [ix("5-year CMT", "2026-12-15")], [], 0),
        ("SOFR rows are hidden and never pick the header", [ix("1-month SOFR", None), ix("5-year CMT", "2026-12-15")], [], 0),
        ("stale observation is flagged", [ix("5-year CMT", "2026-12-15", "2026-12-01")], [], 1),
        ("rate = index + spread", [ix("5-year CMT", "x")], [row(4.7, 2.5, 6.25, 7.2)], 0),
        ("rate = floor when index + spread is lower", [ix("5-year CMT", "x")], [row(3.0, 2.5, 6.25, 6.25)], 0),
        ("wrong rate is flagged", [ix("5-year CMT", "x")], [row(4.7, 2.5, 6.25, 7.0)], 1),
    ]
    ok = 0
    for name, i, r, want in cases:
        got = len(check(i, r, today)); good = got == want; ok += good
        print(("pass " if good else "FAIL ") + name)
    print(f"pass {ok}, fail {len(cases) - ok}")
    return 0 if ok == len(cases) else 1

def live():
    indexes, rates = get("/cre-rates/indexes"), get("/cre-rates")
    probs = check(indexes, rates, dt.date.today())
    for p in probs: print(p)
    print(f"{len(indexes)} indices ({sum(1 for r in indexes if r.get('releaseDate'))} with a releaseDate), "
          f"{len(rates)} rate rows, {len(probs)} problem(s)")
    return 1 if probs else 0

if __name__ == "__main__":
    sys.exit(test() if sys.argv[1:] == ["--test"] else live())
