#!/usr/bin/env python3
"""Fail when pages in the sitemap state different headline numbers, or link to a retired page.

usage: python3 check_claims.py [https://revenuebase.ai] | --selftest
"""
import re, sys, html as H, urllib.request, xml.etree.ElementTree as ET
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

UA = {"User-Agent": "Mozilla/5.0 claims-check"}
RETIRED = ["/old-home"]
DATED = ["/blog/"]  # posts keep the numbers of their day; only compare evergreen pages
CLAIMS = {  # name -> regex whose group(1) is the stated value
    "contacts":  re.compile(r"(\d+(?:\.\d+)?[MB])\+\s*(?:verified\s+|continuously verified\s+)?(?:B2B\s+)?contacts", re.I),
    "companies": re.compile(r"(\d+(?:\.\d+)?[MB])\+\s*companies", re.I),
    "email accuracy": re.compile(r"email verification at (\d+%\+?)", re.I),
}

def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return r.read().decode("utf-8", "replace")

def text(page):
    page = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", page, flags=re.S | re.I)
    return H.unescape(re.sub(r"<[^>]+>", " ", page))

def claims(page):
    t = text(page)
    return {k: sorted(set(rx.findall(t))) for k, rx in CLAIMS.items() if rx.search(t)}

def retired_links(page):
    return sorted({p for p in RETIRED if re.search(r'href="(https?://[^"/]+)?%s/?"' % re.escape(p), page)})

def verdict(pages):
    """pages: {url: html}. Returns a list of problem strings."""
    seen = defaultdict(lambda: defaultdict(list)); problems = []
    for url, page in pages.items():
        for k, vals in (claims(page).items() if not any(d in url for d in DATED) else []):
            for v in vals: seen[k][v].append(url)
        for p in retired_links(page):
            problems.append(f"{url} links to retired page {p}")
        if any(url.rstrip("/").endswith(p) for p in RETIRED):
            problems.append(f"sitemap lists retired page {url}")
    for k, vals in seen.items():
        if len(vals) > 1:
            problems.append(f"{k}: pages disagree: " + "; ".join(f"{v} on {len(u)} page(s)" for v, u in sorted(vals.items())))
    return problems

def selftest():
    a = '<p>435M+ contacts and 24M+ companies, email verification at 98% accuracy</p><a href="/old-home">x</a>'
    b = '<p>390M+ contacts and 60M+ companies, email verification at 97%+</p>'
    c = '<p>435M+ contacts and 24M+ companies</p>'
    cases = [
        (verdict({"https://x/": c, "https://x/blog/2025-notes": b}), 0),  # dated post ignored
        (verdict({"https://x/": c, "https://x/data": c}), 0),
        (verdict({"https://x/": a, "https://x/data": c}), 1),        # retired link only
        (verdict({"https://x/": c, "https://x/old-home": b}), 3),    # listed + contacts + companies
        (verdict({"https://x/": a, "https://x/old-home": b}), 5),    # + link + accuracy
    ]
    ok = sum(len(got) == want for got, want in cases)
    print(f"selftest: pass {ok}, fail {len(cases) - ok}")
    return ok == len(cases)

if __name__ == "__main__":
    if "--selftest" in sys.argv: sys.exit(0 if selftest() else 1)
    origin = (sys.argv[1] if len(sys.argv) > 1 else "https://revenuebase.ai").rstrip("/")
    ns = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
    urls = [l.text.strip() for l in ET.fromstring(get(origin + "/sitemap.xml")).iter(ns + "loc")]
    with ThreadPoolExecutor(4) as ex: pages = dict(zip(urls, ex.map(get, urls)))
    probs = verdict(pages)
    links = [p for p in probs if "links to retired" in p]
    for p in probs:
        if "links to retired" not in p: print("FAIL", p)
    if links: print(f"FAIL {len(links)} of {len(urls)} pages link to /old-home (footer logo), e.g. {links[0].split(' links')[0]}")
    print(f"checked {len(urls)} sitemap URLs: problems {len(probs)}")
    sys.exit(1 if probs else 0)
