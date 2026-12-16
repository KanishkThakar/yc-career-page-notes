#!/usr/bin/env python3
"""Find broken HTML entities in the text CoverForce publishes for search engines and LLMs.

For every URL in sitemap.xml it reads <title>, meta description, og:title, og:description,
twitter:title and twitter:description, decodes them once (as a browser or crawler does) and
flags text that still looks like an entity fragment, e.g. "P&C;" or "&amp;" left over after
decoding. It does the same for every line of llms.txt.

Usage:  python3 check_meta_text.py https://www.coverforce.com      (exit 1 if anything is flagged)
        python3 check_meta_text.py --test
Standard library only. Independent sample by Kanishk Thakar, not affiliated with CoverForce.
"""
import html, re, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor

# after one decode, none of these should remain in visible text
LEFTOVER = re.compile(r"&(?:[A-Za-z]{1,8}|#\d{1,6}|#x[0-9A-Fa-f]{1,6});|\b[A-Z]{1,3}&[A-Z]{1,3};")
TAGS = [
    ("title", re.compile(r"<title[^>]*>(.*?)</title>", re.S)),
    ("description", re.compile(r'<meta[^>]+name="description"[^>]+content="([^"]*)"')),
    ("og:title", re.compile(r'<meta[^>]+property="og:title"[^>]+content="([^"]*)"')),
    ("og:description", re.compile(r'<meta[^>]+property="og:description"[^>]+content="([^"]*)"')),
    ("twitter:title", re.compile(r'<meta[^>]+name="twitter:title"[^>]+content="([^"]*)"')),
    ("twitter:description", re.compile(r'<meta[^>]+name="twitter:description"[^>]+content="([^"]*)"')),
]


def scan_html(page):
    hits = []
    for name, rx in TAGS:
        for raw in rx.findall(page):
            text = html.unescape(raw)
            for m in LEFTOVER.finditer(text):
                hits.append((name, m.group(0), text))
    return hits


def scan_text(txt):
    return [(i + 1, m.group(0), line) for i, line in enumerate(txt.splitlines()) for m in LEFTOVER.finditer(line)]


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "meta-text-check/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def run(site):
    site = site.rstrip("/")
    urls = re.findall(r"<loc>([^<]+)</loc>", fetch(site + "/sitemap.xml"))
    with ThreadPoolExecutor(4) as ex:
        pages = list(ex.map(fetch, urls))
    n = 0
    for u, p in zip(urls, pages):
        for name, frag, text in scan_html(p):
            n += 1
            print("%s  %-20s %-6s %s" % (u.replace(site, "") or "/", name, frag, text[:70]))
    for ln, frag, line in scan_text(fetch(site + "/llms.txt")):
        n += 1
        print("/llms.txt line %-3d %-6s %s" % (ln, frag, line[:70]))
    print("pages checked: %d, tags checked: %d, flagged: %d" % (len(urls), len(urls) * len(TAGS), n))
    return 1 if n else 0


def selftest():
    bad = '<meta name="description" content="leading commercial P&amp;C; carriers"><meta property="og:description" content="handle E&amp;S; compliance">'
    good = '<meta name="description" content="leading commercial P&amp;C carriers"><meta property="og:description" content="handle E&amp;S compliance">'
    double = '<meta name="description" content="Tips &amp;amp; tricks">'
    cases = [
        ("P&C; is flagged in a description", any(f == "P&C;" for _, f, _ in scan_html(bad))),
        ("E&S; is flagged in og:description", any(n == "og:description" and f == "E&S;" for n, f, _ in scan_html(bad))),
        ("correct P&C / E&S pass", scan_html(good) == []),
        ("double-escaped &amp;amp; is flagged", any(f == "&amp;" for _, f, _ in scan_html(double))),
        ("plain AT&T text passes", scan_html('<title>AT&amp;T and D&amp;O cover</title>') == []),
        ("llms.txt line numbers are reported", scan_text("ok\nreach P&C; carriers")[0][0] == 2),
        ("clean llms.txt passes", scan_text("# CoverForce\nP&C carriers, E&S lines") == []),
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
    sys.exit(run(sys.argv[1] if len(sys.argv) > 1 else "https://www.coverforce.com"))
