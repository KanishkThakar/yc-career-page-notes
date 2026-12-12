#!/usr/bin/env python3
"""Post-build check for the Gatsby output (public/): every canonical, og:url and sitemap <loc>
must be on the public host. Usage: check_public_host.py public/ [https://www.airfordable.com]"""
import re, sys, pathlib
def problems(text, host):
    errs = []
    for m in re.finditer(r'<link rel="canonical" href="([^"]+)"', text):
        if not m.group(1).startswith(host + '/'): errs.append('canonical ' + m.group(1))
    for m in re.finditer(r'<meta property="og:url" content="([^"]+)"', text):
        if not m.group(1).startswith(host + '/'): errs.append('og:url ' + m.group(1))
    for m in re.finditer(r'<loc>([^<]+)</loc>', text):
        if not m.group(1).startswith(host + '/'): errs.append('sitemap loc ' + m.group(1))
    return errs
def main(root, host='https://www.airfordable.com'):
    bad = 0
    for f in sorted(pathlib.Path(root).rglob('*')):
        if f.suffix in ('.html', '.xml'):
            for e in problems(f.read_text('utf-8', 'replace'), host): print(f'{f.name}: {e}'); bad += 1
    print(f'{bad} problem(s)'); return 1 if bad else 0
if __name__ == '__main__': sys.exit(main(*sys.argv[1:]))
