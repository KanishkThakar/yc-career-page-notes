#!/usr/bin/env python3
"""Fail if the site's footer "Support" link leads to an empty help center."""
import re, sys, urllib.request
UA = {"User-Agent": "Mozilla/5.0 (support-link-check)"}
def get(u):
    return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30).read().decode("utf-8", "ignore")
def main(site="https://manta.health/"):
    passed = failed = 0
    def check(ok, msg):
        nonlocal passed, failed
        passed += ok; failed += not ok
        print(("pass  " if ok else "FAIL  ") + msg)
    home = get(site)
    m = re.search(r'href="(https://help\.[^"]+)"[^>]*>\s*Support', home)
    check(bool(m), f"footer has a Support link: {m.group(1) if m else None}")
    if m:
        hc = get(m.group(1))
        title = re.search(r"<title>([^<]*)", hc)
        check("doesn't have any articles" not in hc, "help center has at least one article")
        check(bool(title) and "Intercom" != title.group(1).strip(), f"help center <title> is the company's, not the vendor's: {title.group(1).strip() if title else None!r}")
    print(f"pass {passed}, fail {failed}")
    return failed == 0
if __name__ == "__main__":
    sys.exit(0 if main(*sys.argv[1:]) else 1)
