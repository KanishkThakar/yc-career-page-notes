#!/usr/bin/env python3
"""Compare pecanpos.com/sitemap.xml with the pages the homepage links to, and
flag sitemap URLs that answer 200 with a "not found" page.

  python3 check_sitemap.py          # live, exit 1 on any gap or soft 404
  python3 check_sitemap.py --test   # fixture tests, no network

Stdlib only. Independent sample by Kanishk Thakar; not affiliated with Pecan POS.
"""
import html, re, sys, urllib.parse, urllib.request

SITE = "https://pecanpos.com/"
UA = {"User-Agent": "Mozilla/5.0"}
NOT_FOUND = re.compile(r"\b(not found|page not found|post not found|404)\b", re.I)


def get(url):
    r = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30)
    return r.status, r.read().decode("utf-8", "replace")


def norm(u):
    p = urllib.parse.urlsplit(u)
    return urllib.parse.urlunsplit((p.scheme, p.netloc.lower(), p.path.rstrip("/") or "/", "", ""))


def internal_links(page, base=SITE):
    host = urllib.parse.urlsplit(base).netloc
    out = set()
    for h in re.findall(r'<a\b[^>]*href="([^"#]+)"', page):
        u = urllib.parse.urljoin(base, html.unescape(h))
        if urllib.parse.urlsplit(u).netloc == host and urllib.parse.urlsplit(u).query == "":
            out.add(norm(u))
    return out


def soft_404(status, page):
    t = re.search(r"<title[^>]*>(.*?)</title>", page, re.S | re.I)
    return status == 200 and bool(t and NOT_FOUND.search(html.unescape(t.group(1))))


def live():
    _, home = get(SITE)
    _, sm = get(SITE + "sitemap.xml")
    listed = {norm(u) for u in re.findall(r"<loc>([^<]+)</loc>", sm)}
    linked = internal_links(home)
    bad = 0
    for u in sorted(linked - listed):
        bad += 1
        print("NOT IN SITEMAP  " + u.replace("https://pecanpos.com", ""))
    for u in sorted(listed):
        s, page = get(u)
        if soft_404(s, page):
            bad += 1
            print("SOFT 404        %s  (%d, title says not found)" % (u.replace("https://pecanpos.com", ""), s))
    print("%d sitemap URLs, %d pages linked from home, %d problems" % (len(listed), len(linked), bad))
    return 1 if bad else 0


def test():
    home = ('<a href="/pos">POS</a><a href="/kiosk/">Kiosk</a><a href="https://blog.pecanpos.com">Blog</a>'
            '<a href="/get-demo?dealer=1">Dealer</a><a href="#top">top</a><a href="mailto:x@y.z">m</a>')
    cases = [
        ("internal links normalised, external/query/fragment dropped",
         internal_links(home) == {"https://pecanpos.com/pos", "https://pecanpos.com/kiosk"}),
        ("trailing slash and case of host don't matter", norm("https://PecanPOS.com/kiosk/") == "https://pecanpos.com/kiosk"),
        ("200 with 'Post Not Found' title is a soft 404", soft_404(200, "<title>Post Not Found | Pecan POS Blog</title>")),
        ("normal page is not a soft 404", not soft_404(200, "<title>Kiosk POS System | Pecan POS</title>")),
        ("real 404 status is not called soft", not soft_404(404, "<title>Not Found</title>")),
    ]
    for name, ok in cases:
        print(("pass " if ok else "FAIL ") + name)
    failed = sum(not ok for _, ok in cases)
    print("pass %d, fail %d" % (len(cases) - failed, failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(test() if "--test" in sys.argv else live())
