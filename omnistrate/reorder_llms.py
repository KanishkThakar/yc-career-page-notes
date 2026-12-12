#!/usr/bin/env python3
"""Post-build: reorder each llms.txt section to follow the MkDocs nav order, and give bare
"Overview" links their section name. Usage: reorder_llms.py site/llms.txt nav_urls.txt > llms.txt"""
import re, sys
def reorder(llms, nav):
    pos = {u: i for i, u in enumerate(nav)}
    out = []
    for block in re.split(r'\n(?=## )', llms):
        m = re.match(r'## (.+)', block)
        if not m: out.append(block); continue
        lines = block.split('\n'); head = [l for l in lines if not l.startswith('- [')]; items = [l for l in lines if l.startswith('- [')]
        def key(l):
            u = re.search(r'\((https?://[^)\s]+)\)', l).group(1).replace('index.md', '')
            return pos.get(u, 10**6)
        items.sort(key=key)
        sec = m.group(1).strip()
        items = [l.replace('- [Overview](', f'- [{sec}: Overview](', 1) for l in items]
        body = [h for h in head if h.strip()]
        out.append('\n'.join([body[0], ''] + items + ['']))
    return '\n'.join(out)
if __name__ == '__main__':
    print(reorder(open(sys.argv[1]).read(), [l.strip() for l in open(sys.argv[2]) if l.strip()]))
