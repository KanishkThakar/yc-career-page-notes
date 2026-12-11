#!/usr/bin/env python3
"""check_heads.py <sitemap-url> [local-folder]: every URL a page's <head> points at must return 200.
Checks og:image, twitter:image, og:url and rel=canonical on every sitemap page."""
import re, sys, html, os, urllib.request, urllib.parse
def get(u):
    if u.startswith("/"):  # local test against a folder copy of the site
        f = u + ("index.html" if u.endswith("/") else "")
        return (200, open(f, encoding="utf-8", errors="replace").read()) if os.path.isfile(f) else (404, "")
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "head-check"}), timeout=20)
        return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, ""
def attrs(tag):
    return {k.lower(): html.unescape(v) for k, v in re.findall(r'([\w:-]+)="([^"]*)"', tag)}
sitemap = sys.argv[1]
base = sys.argv[2] if len(sys.argv) > 2 else None
def local(u):
    if not base: return u
    p = urllib.parse.urlparse(u); return os.path.abspath(base).rstrip("/") + p.path
_, sm = get(sitemap)
pages = re.findall(r"<loc>([^<]+)</loc>", sm)
cache, passed, failed = {}, 0, 0
for page in pages:
    st, body = get(local(page))
    for tag in re.findall(r"<(?:meta|link)\b[^>]*>", body, re.I):
        a = attrs(tag)
        key = a.get("property") or a.get("name") or a.get("rel")
        if key not in ("og:image", "twitter:image", "og:url", "canonical"): continue
        target = a.get("content") or a.get("href")
        if target not in cache: cache[target] = get(local(target))[0]
        if cache[target] == 200: passed += 1
        else:
            failed += 1
            print(f"FAIL {urllib.parse.urlparse(page).path} {key} -> {target} ({cache[target]})")
print(f"pages {len(pages)}  pass {passed}  fail {failed}")
sys.exit(1 if failed else 0)
