#!/usr/bin/env python3
"""Check every icon, screenshot and shortcut that deepreel.com's <head> and
/manifest.json point to. Exit 1 if any of them is not a 200 image (or page).

  python3 check_icons.py          # live
  python3 check_icons.py --test   # fixture tests, no network

Stdlib only. Independent sample by Kanishk Thakar; not affiliated with DeepReel.
"""
import json, re, sys, urllib.parse, urllib.request

SITE = "https://deepreel.com/"
UA = {"User-Agent": "Mozilla/5.0"}


def fetch(url):
    try:
        r = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30)
        return r.status, r.headers.get("content-type", ""), r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get("content-type", ""), b""


def head_assets(html):
    """(rel, href) for icon / apple-touch-icon / manifest links."""
    out = []
    for tag in re.findall(r"<link\b[^>]*>", html, re.I):
        rel = (re.search(r'rel="([^"]+)"', tag) or [0, ""])[1].lower()
        href = (re.search(r'href="([^"]+)"', tag) or [0, ""])[1]
        if href and ("icon" in rel or rel == "manifest"):
            out.append((rel, href))
    return out


def manifest_assets(m):
    out = [("manifest icon", i["src"]) for i in m.get("icons", [])]
    out += [("manifest screenshot", s["src"]) for s in m.get("screenshots", [])]
    for s in m.get("shortcuts", []):
        out.append(("manifest shortcut url", s["url"]))
        out += [("manifest shortcut icon", i["src"]) for i in s.get("icons", [])]
    return out


def ok(kind, status, ctype):
    if status != 200:
        return False
    if kind == "manifest shortcut url":
        return "html" in ctype
    return ctype.startswith("image/") or ctype.startswith("application/json") or "manifest" in ctype


def live():
    status, _, body = fetch(SITE)
    assets = head_assets(body.decode("utf-8", "replace"))
    man = [h for r, h in assets if r == "manifest"]
    if man:
        _, _, mb = fetch(urllib.parse.urljoin(SITE, man[0]))
        assets += manifest_assets(json.loads(mb))
    bad, seen = 0, set()
    for kind, href in assets:
        url = urllib.parse.urljoin(SITE, href)
        if (kind, url) in seen:
            continue
        seen.add((kind, url))
        s, ct, _ = fetch(url)
        good = ok(kind, s, ct)
        bad += not good
        print("%s %-24s %s %s" % ("ok  " if good else "FAIL", kind, s, href))
    print("%d assets checked, %d broken" % (len(seen), bad))
    return 1 if bad else 0


def test():
    html = ('<link rel="icon" href="/favicon.ico"/><link rel="apple-touch-icon" href="/images/a.png" sizes="180x180"/>'
            '<link rel="manifest" href="/manifest.json"/><link rel="stylesheet" href="/x.css"/>')
    m = {"icons": [{"src": "/i.png"}], "screenshots": [{"src": "/s.png"}],
         "shortcuts": [{"url": "/create", "icons": [{"src": "/c.png"}]}]}
    cases = [
        ("head icons and manifest found, stylesheet ignored",
         head_assets(html) == [("icon", "/favicon.ico"), ("apple-touch-icon", "/images/a.png"), ("manifest", "/manifest.json")]),
        ("manifest icons, screenshots, shortcut url and icon listed",
         [k for k, _ in manifest_assets(m)] == ["manifest icon", "manifest screenshot", "manifest shortcut url", "manifest shortcut icon"]),
        ("404 HTML page is not an icon", not ok("icon", 404, "text/html")),
        ("200 HTML page is not an icon either (soft 404)", not ok("icon", 200, "text/html; charset=utf-8")),
        ("200 PNG is fine", ok("icon", 200, "image/png")),
        ("shortcut url must be a 200 page", ok("manifest shortcut url", 200, "text/html") and not ok("manifest shortcut url", 404, "text/html")),
    ]
    for name, good in cases:
        print(("pass " if good else "FAIL ") + name)
    failed = sum(not g for _, g in cases)
    print("pass %d, fail %d" % (len(cases) - failed, failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(test() if "--test" in sys.argv else live())
