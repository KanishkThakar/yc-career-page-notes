#!/usr/bin/env python3
"""Fetch each page, collect every absolute link, and fail on any that doesn't load.
Usage: python3 check_links.py https://www.g2i.co/ https://www.g2i.co/about ..."""
import re, sys, ssl, urllib.request, urllib.error, concurrent.futures as cf
UA = {"User-Agent": "Mozilla/5.0 (link-check)"}
def fetch(url):
    try:
        r = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20)
        return r.status, r.read().decode("utf-8", "ignore")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except Exception as e:  # TLS / DNS / timeout
        return type(e).__name__ + ": " + str(getattr(e, "reason", e))[:70], ""
def main(pages):
    links = {}
    for p in pages:
        _, html = fetch(p)
        for h in re.findall(r'href="(https?://[^"#]+)"', html):
            if "/_next/" in h or "googletagmanager" in h: continue
            links.setdefault(h, set()).add(p)
    ok = bad = 0
    with cf.ThreadPoolExecutor(4) as ex:
        for link, (status, _) in zip(links, ex.map(fetch, links)):
            good = status == 200
            ok += good; bad += not good
            if not good:
                print(f"FAIL  {link}  ->  {status}  (on {len(links[link])} of {len(pages)} pages)")
    print(f"checked {len(links)} links on {len(pages)} pages: pass {ok}, fail {bad}")
    return bad == 0
if __name__ == "__main__":
    sys.exit(0 if main(sys.argv[1:]) else 1)
