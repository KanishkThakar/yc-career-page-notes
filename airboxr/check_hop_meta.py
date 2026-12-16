#!/usr/bin/env python3
"""Fail if Automation Library (/hop/) pages share one meta description.
Usage: python3 check_hop_meta.py https://www.airboxr.com/sitemap.xml
       python3 check_hop_meta.py --test
Standard library only. Read-only GETs, 4 at a time."""
import re, sys, html, urllib.request, concurrent.futures as cf
from collections import Counter

UA = {"User-Agent": "hop-meta-check/1.0"}

def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30).read().decode("utf8", "ignore")

def meta_description(page):
    m = re.search(r'<meta[^>]+name=["\']description["\'][^>]+content=["\']([^"\']*)', page, re.I)
    return html.unescape(m.group(1)).strip() if m else ""

def problems(descs, limit=160):
    """descs: {url: description}. Returns a list of problem strings."""
    out = []
    counts = Counter(descs.values())
    for url, d in sorted(descs.items()):
        if not d:
            out.append(f"FAIL {url}: no meta description")
        elif counts[d] > 1:
            out.append(f"FAIL {url}: description shared by {counts[d]} hop pages")
        elif len(d) > limit:
            out.append(f"WARN {url}: description is {len(d)} chars (> {limit})")
    return [p for p in out if p.startswith("FAIL")]

def run(sitemap):
    urls = [u for u in re.findall(r"<loc>\s*([^<\s]+)", get(sitemap)) if "/hop/" in u]
    with cf.ThreadPoolExecutor(4) as ex:
        descs = dict(zip(urls, ex.map(lambda u: meta_description(get(u)), urls)))
    probs = problems(descs)
    for p in probs[:10]: print(p)
    if len(probs) > 10: print(f"... and {len(probs) - 10} more")
    uniq = len(set(descs.values()))
    print(f"{len(urls)} hop pages, {uniq} distinct descriptions, {len(probs)} problem(s)")
    return 1 if probs else 0

def test():
    cases = [
        ("all unique", {"a": "Profit by channel.", "b": "Variant sales."}, 0),
        ("two share default", {"a": "Default.", "b": "Default.", "c": "Own."}, 2),
        ("all share default", {str(i): "Default." for i in range(104)}, 104),
        ("missing description", {"a": "", "b": "Own."}, 1),
        ("long but unique is a warning, not a failure", {"a": "x" * 200}, 0),
        ("parser reads attribute", {"a": meta_description('<meta name="description" content="Hi &amp; bye">')}, 0),
        ("parser value", None, None),
    ]
    ok = bad = 0
    for name, descs, want in cases:
        if descs is None:
            good = meta_description('<meta name="description" content="Hi &amp; bye">') == "Hi & bye"
        else:
            good = len(problems(descs)) == want
        ok += good; bad += (not good)
        print(("pass " if good else "FAIL ") + name)
    print(f"pass {ok}, fail {bad}")
    return 1 if bad else 0

if __name__ == "__main__":
    sys.exit(test() if sys.argv[1:] == ["--test"] else run(sys.argv[1] if len(sys.argv) > 1 else "https://www.airboxr.com/sitemap.xml"))
