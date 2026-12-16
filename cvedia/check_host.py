"""check_host.py: every sitemap URL must answer 200 itself, and its canonical and og:url must equal that URL.
usage: python3 check_host.py https://www.cvedia.com/sitemap-index.xml   (live)
       python3 check_host.py --test                                    (fixtures)"""
import re, sys, urllib.request, urllib.error
class NoFollow(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k): return None
OPEN = urllib.request.build_opener(NoFollow)
def fetch(url):
    try:
        r = OPEN.open(urllib.request.Request(url, headers={"User-Agent": "host-check"}), timeout=30)
        return r.status, r.headers.get("Location"), r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get("Location"), ""
def meta(html, pat):
    m = re.search(pat, html, re.I)
    return m.group(1) if m else None
def check_page(url, status, location, html):
    errs = []
    if status != 200: errs.append(f"{url} answers {status} -> {location}")
    else:
        canon = meta(html, r'<link[^>]+rel="canonical"[^>]+href="([^"]+)"')
        og = meta(html, r'<meta[^>]+property="og:url"[^>]+content="([^"]+)"')
        if canon != url: errs.append(f"{url} canonical is {canon}")
        if og != url: errs.append(f"{url} og:url is {og}")
    return errs
def locs(xml): return re.findall(r"<loc>([^<]+)</loc>", xml)
def live(index):
    s, loc, x = fetch(index)
    if s != 200: print(f"FAIL sitemap index answers {s} -> {loc}"); return 1
    urls, bad = [], 0
    for sm in locs(x):
        st, to, body = fetch(sm)
        if st != 200:
            print(f"FAIL sitemap {sm} answers {st} -> {to}"); bad += 1
            body = urllib.request.urlopen(urllib.request.Request(sm, headers={"User-Agent": "host-check"}), timeout=30).read().decode()
        urls += locs(body)
    for u in urls:
        e = check_page(u, *fetch(u))
        bad += bool(e)
        for line in e: print("FAIL", line)
    print(f"checked {len(urls)} pages + sitemaps: fail {bad}")
    return 1 if bad else 0
def tests():
    W = "https://www.cvedia.com/about/"
    ok = f'<link rel="canonical" href="{W}"><meta property="og:url" content="{W}">'
    apex = '<link rel="canonical" href="https://cvedia.com/about/"><meta property="og:url" content="https://cvedia.com/about/">'
    cases = [
        ("fixed page passes", check_page(W, 200, None, ok) == []),
        ("today's page fails on canonical", any("canonical" in e for e in check_page(W, 200, None, apex))),
        ("today's page fails on og:url", any("og:url" in e for e in check_page(W, 200, None, apex))),
        ("redirecting sitemap URL fails", check_page("https://cvedia.com/about/", 301, W, "") != []),
        ("missing canonical fails", check_page(W, 200, None, "<html></html>") != []),
        ("trailing-slash mismatch fails", check_page(W, 200, None, ok.replace('/about/"', '/about"')) != []),
        ("sitemap parser reads locs", locs("<urlset><url><loc>a</loc></url><url><loc>b</loc></url></urlset>") == ["a", "b"]),
    ]
    f = 0
    for name, good in cases:
        print(("pass " if good else "FAIL ") + name); f += not good
    print(f"pass {len(cases)-f}, fail {f}")
    return 1 if f else 0
if __name__ == "__main__":
    sys.exit(tests() if sys.argv[1:] == ["--test"] else live(sys.argv[1] if len(sys.argv) > 1 else "https://www.cvedia.com/sitemap-index.xml"))
