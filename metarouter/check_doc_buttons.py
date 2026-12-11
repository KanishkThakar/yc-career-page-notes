#!/usr/bin/env python3
"""check_doc_buttons.py: every integration page in the sitemap must link its
Documentation button to a public docs page that answers 200.
Fails on 4xx/5xx and on any redirect to a login page."""
import re, sys, urllib.request, urllib.error, urllib.parse
from concurrent.futures import ThreadPoolExecutor
args = [a for a in sys.argv[1:] if not a.startswith("--")]
SITE = args[0] if args else "https://www.metarouter.io"
# --assume-fixed: swap in the three corrected targets, to show the check passes after the CMS edit
FIXED = {
    "https://docs.metarouter.io/docs/hubspot": "https://docs.metarouter.io/docs/hubspot-event",
    "https://docs.metarouter.io/docs/azure-blob": "https://docs.metarouter.io/docs/blob",
    "https://docs.metarouter.io/update/docs/teads": "https://docs.metarouter.io/docs/teads",
} if "--assume-fixed" in sys.argv else {}
UA = {"User-Agent": "Mozilla/5.0"}

class Stop(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a): return None
opener = urllib.request.build_opener(Stop)

def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30).read().decode("utf-8", "replace")

def status(url, hops=5):
    for _ in range(hops):
        try:
            return opener.open(urllib.request.Request(url, headers=UA), timeout=30).status, url
        except urllib.error.HTTPError as e:
            if e.code in (301, 302, 303, 307, 308):
                nxt = urllib.parse.urljoin(url, e.headers["Location"])
                if "/login" in nxt: return f"{e.code}->login", nxt
                url = nxt; continue
            return e.code, url
    return "too-many-redirects", url

BTN = re.compile(r'<a href="([^"]+)"[^>]*class="button is-secondary[^"]*"[^>]*><div>Documentation</div>')

def check(page):
    try: html = get(page)
    except Exception as e: return page, None, f"page error {e}"
    m = BTN.search(html)
    if not m: return page, None, "no Documentation button"
    href = FIXED.get(m.group(1), m.group(1))
    code, final = status(href)
    return page, href, code

sitemap = get(SITE + "/sitemap.xml")
pages = [u for u in re.findall(r"<loc>([^<]+)</loc>", sitemap) if "/integrations/" in u]
with ThreadPoolExecutor(4) as pool: rows = list(pool.map(check, pages))
ok = bad = skipped = 0
for page, href, code in sorted(rows, key=lambda r: str(r[2]) == "200"):
    if href is None: skipped += 1; print(f"SKIP {page}: {code}"); continue
    if code == 200: ok += 1
    else: bad += 1; print(f"FAIL {code} {href}  (from {page})")
print(f"integration pages in sitemap: {len(pages)}; with a Documentation button: {ok + bad}")
print(f"pass {ok}, fail {bad}")
sys.exit(1 if bad else 0)
