#!/usr/bin/env python3
"""Check that a form's terms checkbox is required and links to a page that loads.
Usage: python3 check_terms.py https://korza.com/contacts   |   python3 check_terms.py --test"""
import re, sys, urllib.request, urllib.error
from urllib.parse import urljoin
UA = {"User-Agent": "Mozilla/5.0 terms-check"}

def status(url):
    try:
        return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20).status
    except urllib.error.HTTPError as e:
        return e.code

def problems(page_url, html, get_status=status):
    out = []
    labels = re.findall(r'<label[^>]*>(?:(?!</label>).)*?type="checkbox"(?:(?!</label>).)*</label>', html, re.S)
    terms = [l for l in labels if re.search(r'\bterms\b', re.sub(r'<[^>]+>', ' ', l), re.I)]
    if not terms:
        return ["no checkbox label mentions Terms"]
    for l in terms:
        box = re.search(r'<input[^>]*type="checkbox"[^>]*>', l).group(0)
        if not re.search(r'\srequired\b', box):
            out.append("terms checkbox is not required")
        links = re.findall(r'<a[^>]+href="([^"]+)"', l)
        if not links:
            out.append("terms label has no link")
        for h in links:
            s = get_status(urljoin(page_url, h))
            if s != 200:
                out.append(f"terms link {h} returns {s}")
    return out

def test():
    ok = lambda u: 200
    gone = lambda u: 404
    cases = [
        ('<label><input type="checkbox" id="t"/><span>I accept the Terms</span></label>', ok, 2),
        ('<label><input type="checkbox" required/><span>I accept the <a href="/terms">Terms</a></span></label>', ok, 0),
        ('<label><input type="checkbox" required/><span>I accept the <a href="/terms">Terms</a></span></label>', gone, 1),
        ('<label><input type="checkbox"/><span>I accept the <a href="/privacy-policy">Terms and Privacy Policy</a></span></label>', ok, 1),
        ('<label><input type="checkbox" required=""/>Accept <a href="/privacy-policy">terms</a></label>', ok, 0),
        ('<label><input type="checkbox"/>Subscribe to news</label>', ok, 1),
    ]
    p = f = 0
    for html, st, want in cases:
        got = len(problems("https://example.com/contacts", html, st))
        if got == want: p += 1
        else: f += 1; print("FAIL", html, got, want)
    print(f"pass {p}, fail {f}")
    return f == 0

if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        sys.exit(0 if test() else 1)
    url = sys.argv[1]
    html = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20).read().decode("utf8", "ignore")
    found = problems(url, html)
    for x in found: print("FAIL", url, x)
    print("OK" if not found else f"{len(found)} problem(s)")
    sys.exit(1 if found else 0)
