#!/usr/bin/env python3
"""Follow every sitemap URL (and every internal CTA you list) hop by hop; fail if a chain ends >= 400.
Also reports sitemap entries that redirect at all. Usage: check_redirects.py urls.txt"""
import sys, urllib.request, urllib.error, urllib.parse
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k): return None
OPENER = urllib.request.build_opener(NoRedirect)
def hop(url):
    req = urllib.request.Request(url, method='GET', headers={'User-Agent': 'Mozilla/5.0 (passive check)'})
    try:
        r = OPENER.open(req, timeout=20); return r.status, None
    except urllib.error.HTTPError as e:
        return e.code, (urllib.parse.urljoin(url, e.headers['Location']) if e.headers.get('Location') else None)
def chain(url, fetch=hop, max_hops=8):
    hops = []
    for _ in range(max_hops):
        status, nxt = fetch(url); hops.append((status, url))
        if status in (301, 302, 303, 307, 308) and nxt: url = nxt; continue
        break
    return hops
def main(path, fetch=hop):
    bad = redirected = 0
    for u in [l.strip() for l in open(path) if l.strip()]:
        h = chain(u, fetch)
        if len(h) > 1: redirected += 1
        if h[-1][0] >= 400:
            bad += 1; print('FAIL', ' -> '.join(f'{s} {x}' for s, x in h))
    print(f'checked, redirected {redirected}, dead ends {bad}'); return 1 if bad else 0
if __name__ == '__main__': sys.exit(main(sys.argv[1]))
