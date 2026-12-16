"""Every sitemap URL must declare a canonical (and og:url) that is itself the final URL: same host, 200, no redirect."""
import re, sys, urllib.request, urllib.error, urllib.parse, concurrent.futures as cf

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k): return None
OPEN = urllib.request.build_opener(NoRedirect)

def fetch(url, method="GET"):
    try:
        r = OPEN.open(urllib.request.Request(url, method=method, headers={"User-Agent": "canonical-check"}), timeout=30)
        return r.status, r.read().decode("utf-8", "replace") if method == "GET" else ""
    except urllib.error.HTTPError as e:
        return e.code, ""

def tag(html, attr, name):
    m = re.search(r'<(?:link|meta)[^>]+%s=["\']%s["\'][^>]*(?:href|content)=["\']([^"\']+)' % (attr, name), html, re.I)
    return m.group(1) if m else None

def check_page(url, html, canonical_status):
    problems = []
    canon, og = tag(html, "rel", "canonical"), tag(html, "property", "og:url")
    if not canon: return ["no canonical"]
    if urllib.parse.urlsplit(canon).netloc != urllib.parse.urlsplit(url).netloc:
        problems.append("canonical host %s != %s" % (urllib.parse.urlsplit(canon).netloc, urllib.parse.urlsplit(url).netloc))
    if canonical_status != 200: problems.append("canonical returns %s" % canonical_status)
    if og and og != canon: problems.append("og:url != canonical")
    return problems

def live(sitemap):
    urls = re.findall(r"<loc>([^<]+)</loc>", fetch(sitemap)[1])
    def one(u):
        status, html = fetch(u)
        canon = tag(html, "rel", "canonical")
        cs = fetch(canon, "HEAD")[0] if canon else None
        return u, check_page(u, html, cs)
    with cf.ThreadPoolExecutor(4) as ex: res = list(ex.map(one, urls))
    bad = [(u, p) for u, p in res if p]
    for u, p in bad[:5]: print("FAIL", u, "; ".join(p))
    print("pass %d, fail %d (of %d sitemap URLs)" % (len(res) - len(bad), len(bad), len(res)))
    return 1 if bad else 0

if __name__ == "__main__":
    sys.exit(live(sys.argv[1] if len(sys.argv) > 1 else "https://www.eplus.com/sitemap.xml"))
