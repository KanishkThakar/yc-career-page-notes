#!/usr/bin/env python3
"""For every URL in autopilot.is's sitemap, read the meta description,
og:description and twitter:description. Fail on starter-template text, on empty
descriptions, and report descriptions shared by many pages.

  python3 check_descriptions.py          # live, exit 1 on template/empty text
  python3 check_descriptions.py --test   # fixture tests, no network

Stdlib only. Independent sample by Kanishk Thakar; not affiliated with Autopilot.
"""
import collections, html, re, sys, urllib.request

INDEX = "https://autopilot.is/sitemap-index.xml"
UA = {"User-Agent": "Mozilla/5.0"}
TEMPLATE = [r"sample project", r"combine next\.js", r"lorem ipsum", r"title of the project", r"my (next|astro) (app|site)"]


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30).read().decode("utf-8", "replace")


def meta(page, attr, name):
    m = re.search(r'<meta\s+%s="%s"\s+content="([^"]*)"' % (attr, re.escape(name)), page, re.I) or \
        re.search(r'<meta\s+content="([^"]*)"\s+%s="%s"' % (attr, re.escape(name)), page, re.I)
    return html.unescape(m.group(1)).strip() if m else None


def problems(page):
    out = []
    for attr, name in (("name", "description"), ("property", "og:description"), ("name", "twitter:description")):
        v = meta(page, attr, name)
        if not v:
            out.append("%s missing" % name)
        elif any(re.search(p, v, re.I) for p in TEMPLATE):
            out.append("%s is starter text" % name)
    return out


def live():
    urls = []
    for sm in re.findall(r"<loc>([^<]+)</loc>", get(INDEX)):
        urls += re.findall(r"<loc>([^<]+)</loc>", get(sm))
    bad, shared = 0, collections.Counter()
    for u in urls:
        page = get(u)
        shared[meta(page, "name", "description") or ""] += 1
        p = problems(page)
        bad += bool(p)
        print(("FAIL " if p else "ok   ") + u.replace("https://autopilot.is", "") + ("  " + "; ".join(p) if p else ""))
    top, n = shared.most_common(1)[0]
    print("%d pages checked, %d with starter or missing descriptions; most common description is on %d pages: %r"
          % (len(urls), bad, n, top[:60]))
    return 1 if bad else 0


def test():
    starter = ('<meta name="description" content="A sample project showing how to combine Next.js and your preferred frontend technology." />'
               '<meta property="og:description" content="A sample project showing how to combine Next.js and your preferred frontend technology." />'
               '<meta name="twitter:description" content="A sample project showing how to combine Next.js and your preferred frontend technology." />')
    good = ('<meta name="description" content="Route payments across PSPs." /><meta property="og:description" content="Route payments across PSPs." />'
            '<meta name="twitter:description" content="Route payments across PSPs." />')
    cases = [
        ("starter text flagged on all three tags", problems(starter) == ["description is starter text", "og:description is starter text", "twitter:description is starter text"]),
        ("real description passes", problems(good) == []),
        ("missing tags reported", problems("<head></head>") == ["description missing", "og:description missing", "twitter:description missing"]),
        ("content-first attribute order read", meta('<meta content="X &amp; Y" name="description">', "name", "description") == "X & Y"),
        ("empty content counts as missing", "description missing" in problems('<meta name="description" content="" />' + good[good.index("<meta property"):])),
    ]
    for name, ok in cases:
        print(("pass " if ok else "FAIL ") + name)
    failed = sum(not ok for _, ok in cases)
    print("pass %d, fail %d" % (len(cases) - failed, failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(test() if "--test" in sys.argv else live())
