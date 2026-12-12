#!/usr/bin/env python3
"""CI lint for x402 URLs in docs. Usage: check_x402_docs.py <dir> [<dir> ...]
Fails on: x402 REST URLs not on pro-api.coinmarketcap.com, x402 MCP URLs not on mcp.coinmarketcap.com,
and documented x402 REST paths that are not in ROUTES (routes the live server answers with payment options)."""
import re, sys, pathlib
REST_HOST, MCP_URL = 'https://pro-api.coinmarketcap.com', 'https://mcp.coinmarketcap.com/x402/mcp'
ROUTES = {'/x402/v3/cryptocurrency/quotes/latest', '/x402/v3/cryptocurrency/listings/latest',
          '/x402/v1/dex/search', '/x402/v4/dex/pairs/quotes/latest'}
URL = re.compile(r'https://[a-z0-9.-]*coinmarketcap\.com(/x402/[A-Za-z0-9_/\-]+)')
PATH = re.compile(r'(?<![\w.])(/x402/v\d/[a-z0-9_/\-]+)')
def lint(text):
    errs = []
    for m in URL.finditer(text):
        full, path = m.group(0), m.group(1).rstrip('/')
        if path == '/x402/mcp':
            if full != MCP_URL: errs.append(f'MCP URL {full} -> use {MCP_URL}')
        elif not full.startswith(REST_HOST + '/'): errs.append(f'REST host in {full} -> use {REST_HOST}')
    for m in PATH.finditer(text):
        if m.group(1).rstrip('/') not in ROUTES: errs.append(f'unknown x402 route {m.group(1)}')
    return errs
def main(dirs):
    bad = 0
    for d in dirs:
        for f in sorted(pathlib.Path(d).rglob('*')):
            if f.suffix in ('.md', '.example', '.json') or f.name == '.env.example':
                for e in lint(f.read_text('utf-8', 'replace')): print(f'{f}: {e}'); bad += 1
    print(f'{bad} problem(s)'); return 1 if bad else 0
if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
