#!/usr/bin/env python3
"""Fail if robots.txt's sitemap doesn't cover the site's own published URLs."""
import re, sys, urllib.request, urllib.parse
HOST = "marrinadecisions.com"
def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "sitemap-check"})
    return urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "ignore")
def locs(xml):
    return [m.strip() for m in re.findall(r"<loc>(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?</loc>", xml, re.S)]
def main(index_url):
    passed = failed = 0
    def check(ok, msg):
        nonlocal passed, failed
        passed += ok; failed += (not ok)
        print(("pass  " if ok else "FAIL  ") + msg)
    xml = get(index_url)
    top = locs(xml)
    off = [u for u in top if urllib.parse.urlparse(u).hostname not in (HOST, "www." + HOST)]
    check(not off, f"{index_url}: {len(top)} <loc>, {len(off)} on another host {off[:1]}")
    is_index = "<sitemapindex" in xml
    check(is_index, "served file is a <sitemapindex> (AIOSEO), not a static <urlset>")
    children = top if is_index else []
    total = 0
    for c in children:
        n = len(re.findall(r"<url>", get(c)))
        total += n
        check(n > 0, f"{c}: {n} URLs")
    check(total >= 500, f"URLs reachable from {index_url}: {total} (expect ~508)")
    print(f"pass {passed}, fail {failed}")
    return failed == 0
if __name__ == "__main__":
    sys.exit(0 if main(sys.argv[1] if len(sys.argv) > 1 else f"https://{HOST}/sitemap.xml") else 1)
