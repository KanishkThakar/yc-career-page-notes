#!/usr/bin/env python3
"""Link check for marcopololearning.com (standard library only).

Crawls every same-site page reachable from the homepage (concurrency 4) and
checks every same-site URL it finds, both in href attributes and written out
in page text (legal pages cite URLs as text). Any non-200 fails.

  python3 check_links.py          # live site, exit 1 on any broken URL
  python3 check_links.py --test   # fixture tests
"""
import concurrent.futures as cf
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

START = "https://www.marcopololearning.com/"
HOSTS = {"www.marcopololearning.com", "marcopololearning.com"}
SKIP = re.compile(r"\.(css|js|png|jpe?g|svg|webp|gif|ico|pdf|mp4)$", re.I)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


OPENER = urllib.request.build_opener(NoRedirect)


def fetch(url, hops=5):
    """Return (final status after up to 5 redirects, body). A redirect that ends in 404 is a 404."""
    try:
        r = OPENER.open(urllib.request.Request(url, headers={"User-Agent": "link-check"}), timeout=30)
        return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        if e.code in (301, 302, 307, 308) and hops and e.headers.get("Location"):
            return fetch(urllib.parse.urljoin(url, e.headers["Location"]), hops - 1)
        return e.code, ""
    except Exception:
        return "ERR", ""


def urls_in(page_url, body):
    """Same-site URLs in href attributes and anywhere else in the page
    (legal text cites URLs; share buttons build them in inline scripts)."""
    found = set()
    for h in re.findall(r'href="([^"]+)"', body):
        if not h.startswith("#"):
            found.add(urllib.parse.urljoin(page_url, h).split("#")[0])
    text = re.sub(r"<[^>]+>", " ", body)
    for u in re.findall(r"https?://(?:www\.)?marcopololearning\.com/[^\s\"'<>)]*", text + " " + body):
        found.add(u.rstrip(".,;"))
    return {u for u in found if urllib.parse.urlparse(u).netloc in HOSTS and not SKIP.search(urllib.parse.urlparse(u).path)}


def crawl(fetcher, start=START, limit=500):
    status, refs, queue, seen = {}, {}, [start], {start}
    while queue and len(status) < limit:
        batch, queue = queue[:8], queue[8:]
        with cf.ThreadPoolExecutor(4) as ex:
            results = list(ex.map(fetcher, batch))
        for url, (code, body) in zip(batch, results):
            status[url] = code
            for u in urls_in(url, body):
                refs.setdefault(u, set()).add(url)
                if u not in seen:
                    seen.add(u)
                    queue.append(u)
    broken = {u: sorted(refs.get(u, [])) for u, c in status.items() if c != 200}
    return status, broken


def main():
    status, broken = crawl(fetch)
    print(f"same-site URLs checked: {len(status)}; broken: {len(broken)}")
    for u, frm in sorted(broken.items()):
        print(f"  FAIL {status[u]} {u}")
        for f in frm:
            print(f"      linked from {f}")
    return 1 if broken else 0


def test():
    site = {
        "https://www.marcopololearning.com/": (200, '<a href="/a">A</a> <a href="/b#x">B</a> <a href="https://x.com/">ext</a>'),
        "https://www.marcopololearning.com/a": (200, '<p>see https://www.marcopololearning.com/terms.html for terms.</p> <img src="/i.png">'),
        "https://www.marcopololearning.com/b": (200, '<a href="/a">back</a>'),
        "https://www.marcopololearning.com/terms.html": (404, ""),
    }
    fake = lambda u: site.get(u, (404, ""))
    status, broken = crawl(fake)
    cases = [
        ("follows links and strips #fragments", "https://www.marcopololearning.com/b" in status),
        ("finds a URL written in page text", "https://www.marcopololearning.com/terms.html" in status),
        ("trims trailing punctuation from text URLs", not any(u.endswith(".") for u in status)),
        ("reports the 404 and where it is linked from", broken == {"https://www.marcopololearning.com/terms.html": ["https://www.marcopololearning.com/a"]}),
        ("ignores other hosts and images", not any("x.com" in u or u.endswith(".png") for u in status)),
        ("visits each URL once", len(status) == 4),
    ]
    _, clean = crawl(lambda u: (200, "") if u.endswith("/") else (404, ""))
    cases.append(("a clean site passes", clean == {}))
    ok = sum(1 for _, p in cases if p)
    for name, p in cases:
        print(("pass " if p else "FAIL ") + name)
    print(f"pass {ok}, fail {len(cases) - ok}")
    return 0 if ok == len(cases) else 1


if __name__ == "__main__":
    sys.exit(test() if "--test" in sys.argv else main())
