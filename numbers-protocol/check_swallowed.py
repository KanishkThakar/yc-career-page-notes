#!/usr/bin/env python3
"""Fail the docs build if any page contains text that the browser will parse as an
unknown HTML element and so never show (e.g. "\\<recruit AT numbersprotocol.io>").
Usage: python3 check_swallowed.py site/   (run after `mkdocs build`)"""
import re, sys, pathlib
KNOWN = set("a abbr address area article aside audio b base bdi bdo blockquote body br button canvas caption cite code col colgroup data datalist dd del details dfn dialog div dl dt em embed fieldset figcaption figure footer form h1 h2 h3 h4 h5 h6 head header hgroup hr html i iframe img input ins kbd label legend li link main map mark menu meta meter nav noscript object ol optgroup option output p param picture pre progress q rp rt ruby s samp script search section select slot small source span strong style sub summary sup table tbody td template textarea tfoot th thead time title tr track u ul var video wbr svg path g circle rect line polyline polygon defs use symbol clippath lineargradient radialgradient stop mask filter text tspan ellipse foreignobject".split())
TAG = re.compile(r"<([a-zA-Z][^\s/<>]*)(\s[^<>]*)?/?>")
def swallowed(html):
    body = re.sub(r'<(script|style|pre|code)\b.*?</\1>', '', html, flags=re.S | re.I)
    return [m.group(0) for m in TAG.finditer(body) if m.group(1).lower() not in KNOWN and '-' not in m.group(1)]
def main(root):
    bad = 0
    for f in sorted(pathlib.Path(root).rglob('*.html')):
        for tag in swallowed(f.read_text('utf-8', 'replace')):
            print(f'{f}: hidden by the browser: {tag}'); bad += 1
    print(f'{bad} swallowed snippet(s)'); return 1 if bad else 0
if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else 'site'))
