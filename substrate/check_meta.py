#!/usr/bin/env python3
"""For every URL in joinsubstrate.com/sitemap.xml, read <title>, meta description,
og:image and the number of <h1>s. Fail when titles or descriptions repeat across
pages, or when og:image is an SVG (LinkedIn, X, Facebook and Slack don't render SVG previews).

  python3 check_meta.py          # live, exit 1 on any problem
  python3 check_meta.py --test   # fixture tests, no network

Stdlib only. Independent sample by Kanishk Thakar; not affiliated with Substrate.
"""
import collections, html, re, sys, urllib.request

SITEMAP = "https://www.joinsubstrate.com/sitemap.xml"
UA = {"User-Agent": "Mozilla/5.0"}


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30).read().decode("utf-8", "replace")


def meta(page):
    g = lambda p: html.unescape((re.search(p, page, re.S | re.I) or [None, ""])[1]).strip()
    return {
        "title": g(r"<title[^>]*>(.*?)</title>"),
        "description": g(r'<meta\s+name="description"\s+content="([^"]*)"'),
        "og_image": g(r'<meta\s+property="og:image"\s+content="([^"]*)"'),
        "h1": len(re.findall(r"<h1[\s>]", page, re.I)),
    }


def problems(pages):
    """pages: {url: meta}. Returns list of problem strings."""
    out = []
    for field in ("title", "description"):
        groups = collections.defaultdict(list)
        for u, m in pages.items():
            groups[m[field]].append(u)
        for v, us in groups.items():
            if len(us) > 1:
                out.append("%s shared by %d of %d pages: %r" % (field, len(us), len(pages), v[:70]))
    svg = [u for u, m in pages.items() if m["og_image"].lower().split("?")[0].endswith(".svg")]
    if svg:
        out.append("og:image is SVG on %d of %d pages" % (len(svg), len(pages)))
    return out


def live():
    urls = re.findall(r"<loc>([^<]+)</loc>", get(SITEMAP))
    pages = {u: meta(get(u)) for u in urls}
    for u, m in pages.items():
        print("%-32s h1=%d  %s" % (u.replace("https://www.joinsubstrate.com", "") or "/", m["h1"], m["title"][:60]))
    p = problems(pages)
    for x in p:
        print("FAIL " + x)
    print("%d pages checked, %d problems" % (len(pages), len(p)))
    return 1 if p else 0


def test():
    a = {"title": "T | S", "description": "D", "og_image": "https://x/i.svg", "h1": 1}
    b = {"title": "Dealers | S", "description": "D2", "og_image": "https://x/i.png", "h1": 1}
    cases = [
        ("same title + description on two pages flagged", len(problems({"/": a, "/d": dict(a)})) == 3),
        ("distinct titles and PNG pass", problems({"/": b, "/d": dict(b, title="Other | S", description="D3")}) == []),
        ("svg detected with query string", problems({"/": dict(b, og_image="https://x/i.SVG?w=1200")}) == ["og:image is SVG on 1 of 1 pages"]),
        ("meta parser reads fields", meta('<title>A &amp; B</title><meta name="description" content="d"><meta property="og:image" content="x.svg"><h1>h</h1><h1 class=x>h</h1>')
         == {"title": "A & B", "description": "d", "og_image": "x.svg", "h1": 2}),
    ]
    for name, ok in cases:
        print(("pass " if ok else "FAIL ") + name)
    failed = sum(not ok for _, ok in cases)
    print("pass %d, fail %d" % (len(cases) - failed, failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(test() if "--test" in sys.argv else live())
