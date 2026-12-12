#!/usr/bin/env python3
"""Post-publish head check for strac.io pages.
Fails a page whose canonical is not an https://www.strac.io page URL, that has more
than one <title>, that embeds a second <html>/<head> document, or whose title is just "Strac".
Usage: check_head.py URL_OR_FILE [...]"""
import re, sys, urllib.request
from urllib.parse import urlparse

def attr(tag, name):
    m = re.search(r'\b%s="([^"]*)"' % name, tag, re.I)
    return m.group(1) if m else None

def problems(html, page_url):
    out = []
    canon = [attr(t, 'href') for t in re.findall(r'<link\b[^>]*>', html, re.I)
             if re.search(r'\brel="canonical"', t, re.I)]
    if len(canon) != 1:
        out.append(f'{len(canon)} canonical tags')
    for c in canon:
        u = urlparse(c or '')
        if u.netloc != 'www.strac.io' or re.search(r'\.(png|jpe?g|webp|gif|svg|pdf)$', u.path, re.I):
            out.append(f'canonical points off-page: {c}')
        elif u.path.rstrip('/') != urlparse(page_url).path.rstrip('/'):
            out.append(f'canonical points to another page: {c}')
    titles = re.findall(r'<title>(.*?)</title>', html, re.I | re.S)
    if len(titles) != 1:
        out.append(f'{len(titles)} <title> elements')
    if titles and titles[0].strip() == 'Strac':
        out.append('title is just "Strac"')
    if len(re.findall(r'<head\b', html, re.I)) > 1:
        out.append('a second <head> inside the page (pasted full HTML document)')
    return out

def load(arg):
    if arg.startswith('http'):
        req = urllib.request.Request(arg, headers={'User-Agent': 'strac-head-check'})
        return urllib.request.urlopen(req, timeout=30).read().decode('utf-8', 'replace'), arg
    page = open(arg).readline().strip()          # first line of a saved file = its URL
    return open(arg).read(), page.lstrip('<!-- ').rstrip(' -->')

if __name__ == '__main__':
    bad = 0
    for a in sys.argv[1:]:
        html, url = load(a)
        p = problems(html, url)
        print(('FAIL ' if p else 'ok   ') + url + ('  ' + '; '.join(p) if p else ''))
        bad += bool(p)
    sys.exit(1 if bad else 0)
