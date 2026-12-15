"""List sitemap URLs that should not be there: noindex, redirects/login walls, 404 templates, placeholders, clones."""
import re, sys, urllib.request, concurrent.futures as cf

SITE = "https://www.quantumloopai.com"
UA = {"User-Agent": "Mozilla/5.0 (sitemap-check)"}
PLACEHOLDER = re.compile(r"lorem ipsum", re.I)
SLUG_SMELL = re.compile(r"/kb-404$|-clone$|/kb-search-results$")

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None
opener = urllib.request.build_opener(NoRedirect)

def fetch(url):
    try:
        r = opener.open(urllib.request.Request(url, headers=UA), timeout=30)
        return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, ""

def problems(url, status, html):
    out = []
    if status != 200:
        out.append(f"status {status}")
    if SLUG_SMELL.search(url):
        out.append("template/clone slug")
    m = re.search(r'<meta[^>]+name="robots"[^>]+content="([^"]*)"', html, re.I)
    if m and "noindex" in m.group(1).lower():
        out.append("noindex")
    title = re.search(r"<title[^>]*>(.*?)</title>", html, re.S | re.I)
    if title and PLACEHOLDER.search(title.group(1)):
        out.append("placeholder title")
    return out

def selftest():
    cases = [
        (("https://x/a", 200, '<title>Real</title>'), []),
        (("https://x/b", 200, '<meta name="robots" content="noindex,nofollow"><title>B</title>'), ["noindex"]),
        (("https://x/help/kb-404", 200, "<title>404</title>"), ["template/clone slug"]),
        (("https://x/c", 307, ""), ["status 307"]),
        (("https://x/news/x", 200, "<title>What is Lorem Ipsum?</title>"), ["placeholder title"]),
        (("https://x/faqs-clone", 200, "<title>F</title>"), ["template/clone slug"]),
    ]
    ok = sum(problems(*a) == want for a, want in cases)
    print(f"selftest: pass {ok}, fail {len(cases) - ok}")
    return ok == len(cases)

if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(0 if selftest() else 1)
    robots = fetch(SITE + "/robots.txt")[1]
    print("robots.txt Sitemap line:", "yes" if re.search(r"(?im)^sitemap:", robots) else "MISSING")
    urls = [u for u in re.findall(r"<loc>([^<]+)</loc>", fetch(SITE + "/sitemap.xml")[1]) if "/hubfs/" not in u]
    with cf.ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(lambda u: (u, *fetch(u)), urls))
    bad = [(u, problems(u, s, h)) for u, s, h in rows]
    bad = [(u, p) for u, p in bad if p]
    for u, p in bad:
        print(f"FAIL {u.replace(SITE, '')}  [{', '.join(p)}]")
    print(f"sitemap URLs {len(urls)} · pass {len(urls) - len(bad)}, fail {len(bad)}")
    sys.exit(0 if not bad else 1)
