#!/usr/bin/env python3
"""Fail if the sitemap or a hub page points at a URL that does not answer 200.

usage: python3 check_sitemap_links.py [https://www.imagine.art] | --selftest
Reads sitemap.xml (and every child sitemap), plus the links on the hub pages
in HUBS, and checks each same-site URL without following redirects.
"""
import re, sys, urllib.request, urllib.parse, xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor

UA = {"User-Agent": "Mozilla/5.0 sitemap-link-check"}
NS = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
HUBS = ["/insights"]

class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k): return None
_op = urllib.request.build_opener(_NoRedirect)

def status(url):
    try:
        return _op.open(urllib.request.Request(url, headers=UA), timeout=30).status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception:
        return 0

def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return r.read().decode("utf-8", "replace")

def sitemap(url):
    """Return (page_urls, empty_child_sitemaps)."""
    root = ET.fromstring(fetch(url)); pages, empty = [], []
    if root.tag == NS + "sitemapindex":
        for loc in root.iter(NS + "loc"):
            child, _ = sitemap(loc.text.strip())
            if not child: empty.append(loc.text.strip())
            pages += child
        return pages, empty
    return [l.text.strip() for l in root.iter(NS + "loc")], empty

def verdict(source, url, code):
    """One line per problem; None when the URL is fine."""
    if code == 200: return None
    kind = {301: "redirects", 302: "redirects", 307: "redirects", 308: "redirects",
            404: "is missing (404)", 410: "is gone (410)"}.get(code, f"answers {code}")
    return f"{source} lists {url}, which {kind}"

def selftest():
    cases = [(200, None), (410, "is gone (410)"), (308, "redirects"), (404, "is missing (404)"), (500, "answers 500")]
    ok = sum((verdict("sitemap", "https://x/a", c) is None) if want is None
             else (want in (verdict("sitemap", "https://x/a", c) or "")) for c, want in cases)
    print(f"selftest: pass {ok}, fail {len(cases) - ok}")
    return ok == len(cases)

if __name__ == "__main__":
    if "--selftest" in sys.argv: sys.exit(0 if selftest() else 1)
    origin = (sys.argv[1] if len(sys.argv) > 1 else "https://www.imagine.art").rstrip("/")
    host = urllib.parse.urlparse(origin).netloc
    pages, empty = sitemap(origin + "/sitemap.xml")
    todo = [("sitemap", u) for u in dict.fromkeys(pages)]
    for hub in HUBS:
        for href in set(re.findall(r'href="([^"#?]+)"', fetch(origin + hub))):
            u = urllib.parse.urljoin(origin + hub, href)
            if urllib.parse.urlparse(u).netloc == host and "/insights/" in u:
                todo.append((hub, u))
    with ThreadPoolExecutor(4) as ex:
        codes = list(ex.map(lambda t: status(t[1]), todo))
    problems = [v for (src, u), c in zip(todo, codes) if (v := verdict(src, u, c))]
    problems += [f"sitemap index lists {e}, which has no URLs" for e in empty]
    for p in problems: print("FAIL", p)
    print(f"checked {len(todo)} URLs ({len(pages)} from the sitemap): problems {len(problems)}")
    sys.exit(1 if problems else 0)
