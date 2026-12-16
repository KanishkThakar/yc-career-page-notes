#!/usr/bin/env python3
"""Sitemap regression test for tilda.bio (standard library only).

Every URL in sitemap.xml must:
  1. return 200,
  2. have a <title> that no other sitemap URL uses (unless it canonicalises elsewhere),
  3. have og:title equal to <title>,
  4. not be a leftover page (/404, /home-N).
Pages whose path names "terms" must not be titled "Privacy Policy".

  python3 check_sitemap.py          # check the live site, exit 1 on any failure
  python3 check_sitemap.py --test   # fixture tests
"""
import concurrent.futures as cf
import html
import re
import sys
import urllib.error
import urllib.request

SITE = "https://tilda.bio"


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "sitemap-check"})
    try:
        r = urllib.request.urlopen(req, timeout=30)
        return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, ""


def meta(body, pattern):
    m = re.search(pattern, body, re.I | re.S)
    return html.unescape(m.group(1)).strip() if m else ""


def page_info(url, status, body):
    return {
        "url": url,
        "status": status,
        "title": meta(body, r"<title[^>]*>(.*?)</title>"),
        "og_title": meta(body, r'<meta[^>]+property="og:title"[^>]+content="([^"]*)"'),
        "canonical": meta(body, r'<link[^>]+rel="canonical"[^>]+href="([^"]*)"') or url,
    }


def problems(pages):
    out = []
    by_title = {}
    for p in pages:
        path = re.sub(r"^https?://[^/]+", "", p["url"]) or "/"
        if p["status"] != 200:
            out.append((p["url"], f"status {p['status']}"))
            continue
        if re.fullmatch(r"/(404|home-\d+)/?", path):
            out.append((p["url"], "leftover page listed in sitemap"))
        if p["og_title"] and p["og_title"] != p["title"]:
            out.append((p["url"], "og:title differs from <title>"))
        if "terms" in path and "privacy policy" in p["title"].lower():
            out.append((p["url"], f'terms page titled "{p["title"]}"'))
        if p["canonical"].rstrip("/") == p["url"].rstrip("/"):
            by_title.setdefault(p["title"], []).append(p["url"])
    for title, urls in by_title.items():
        if len(urls) > 1:
            for u in urls:
                out.append((u, f'title "{title}" shared by {len(urls)} self-canonical URLs'))
    return out


def live():
    status, xml = fetch(SITE + "/sitemap.xml")
    urls = re.findall(r"<loc>(.*?)</loc>", xml)
    with cf.ThreadPoolExecutor(4) as ex:
        pages = list(ex.map(lambda u: page_info(u, *fetch(u)), urls))
    found = problems(pages)
    bad_urls = sorted({u for u, _ in found})
    print(f"sitemap URLs: {len(urls)}; URLs with a problem: {len(bad_urls)}; problems: {len(found)}")
    for u, why in sorted(found):
        print(f"  FAIL {u}  {why}")
    return 1 if found else 0


def test():
    P = lambda url, title, status=200, og=None, canon=None: {
        "url": url, "status": status, "title": title,
        "og_title": title if og is None else og, "canonical": canon or url}
    cases = []
    r = problems([P("https://x/404", "", status=404)])
    cases.append(("a 404 in the sitemap fails", r == [("https://x/404", "status 404")]))
    r = problems([P("https://x/home-4", "Home")])
    cases.append(("a /home-N copy fails", ("https://x/home-4", "leftover page listed in sitemap") in r))
    r = problems([P("https://x/ceos-message", "CEO's Message"), P("https://x/ophthalmology", "CEO's Message")])
    cases.append(("two pages, one title: both flagged", len(r) == 2))
    r = problems([P("https://x/a", "A"), P("https://x/b", "A", canon="https://x/a")])
    cases.append(("a page that canonicalises away may share a title", r == []))
    r = problems([P("https://x/terms-and-conditions", "Privacy Policy | X")])
    cases.append(("terms page titled Privacy Policy fails", len(r) == 1 and "terms page" in r[0][1]))
    r = problems([P("https://x/a", "A", og="B")])
    cases.append(("og:title mismatch fails", r == [("https://x/a", "og:title differs from <title>")]))
    r = problems([P("https://x/", "Home"), P("https://x/careers", "Careers"), P("https://x/terms", "Terms")])
    cases.append(("a clean sitemap passes", r == []))
    ok = sum(1 for _, p in cases if p)
    for name, p in cases:
        print(("pass " if p else "FAIL ") + name)
    print(f"pass {ok}, fail {len(cases) - ok}")
    return 0 if ok == len(cases) else 1


if __name__ == "__main__":
    sys.exit(test() if "--test" in sys.argv else live())
