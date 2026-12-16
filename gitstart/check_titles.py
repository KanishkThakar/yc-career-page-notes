#!/usr/bin/env python3
"""For every URL in gitstart.com's sitemap, read the <title> and report titles
that never name the company, and titles shared by more than one page.

  python3 check_titles.py          # live, exit 1 if any title lacks the brand
  python3 check_titles.py --test   # fixture tests, no network

Stdlib only. Independent sample by Kanishk Thakar; not affiliated with GitStart.
"""
import collections, html, re, sys, urllib.request

INDEX = "https://gitstart.com/sitemap-index.xml"
BRAND = "gitstart"
UA = {"User-Agent": "Mozilla/5.0"}


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30).read().decode("utf-8", "replace")


def title(page):
    m = re.search(r"<title[^>]*>(.*?)</title>", page, re.S | re.I)
    return re.sub(r"\s+", " ", html.unescape(m.group(1))).strip() if m else ""


def problems(titles):
    """titles: {url: title}. Returns (no_brand_urls, duplicate_groups)."""
    no_brand = [u for u, t in titles.items() if BRAND not in t.lower()]
    groups = collections.defaultdict(list)
    for u, t in titles.items():
        groups[t].append(u)
    dups = {t: us for t, us in groups.items() if len(us) > 1}
    return no_brand, dups


def live():
    urls = []
    for sm in re.findall(r"<loc>([^<]+)</loc>", get(INDEX)):
        urls += re.findall(r"<loc>([^<]+)</loc>", get(sm))
    titles = {u: title(get(u)) for u in urls}
    no_brand, dups = problems(titles)
    for u in no_brand:
        print("NO BRAND  %-60s %s" % (u.replace("https://gitstart.com", ""), titles[u]))
    for t, us in dups.items():
        print("DUPLICATE %r on %d pages" % (t, len(us)))
    print("%d pages checked, %d titles without 'GitStart', %d titles shared by 2+ pages" % (len(urls), len(no_brand), len(dups)))
    return 1 if no_brand else 0


def test():
    t = {"/a": "Blog | ○˚", "/b": "Blog | ○˚", "/c": "Welcome to GitStart | GitStart's Documentation", "/d": "GitStart - Accelerate | ○˚"}
    nb, d = problems(t)
    cases = [
        ("glyph-only suffix has no brand", nb == ["/a", "/b"]),
        ("brand anywhere in title counts", "/d" not in nb and "/c" not in nb),
        ("duplicate titles grouped", d == {"Blog | ○˚": ["/a", "/b"]}),
        ("title read with entities and whitespace", title("<title>\n Blog &amp; news | ○˚ </title>") == "Blog & news | ○˚"),
        ("missing title is empty and has no brand", title("<html></html>") == "" and problems({"/x": ""})[0] == ["/x"]),
    ]
    for name, ok in cases:
        print(("pass " if ok else "FAIL ") + name)
    failed = sum(not ok for _, ok in cases)
    print("pass %d, fail %d" % (len(cases) - failed, failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(test() if "--test" in sys.argv else live())
