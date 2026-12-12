#!/usr/bin/env python3
"""Passive check of the x402 routes documented in OpenCMC skills (no payment is ever sent).
For each documented path: GET on the documented host and on pro-api; record status and whether
the 402 body lists payment options (configured route) or says 'Path not configured'."""
import re, glob, json, sys, urllib.request, urllib.error, datetime
root = sys.argv[1]
docs = {}
for f in glob.glob(root + '/skills/cmc-x402/**/*.md', recursive=True):
    for m in re.finditer(r'(/x402/v\d/[a-z0-9_/\-]+)', open(f).read()):
        docs.setdefault(m.group(1).rstrip('/'), set()).add(f.split('skills/')[1])
def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (passive check)', 'Accept': 'application/json'})
    try:
        r = urllib.request.urlopen(req, timeout=30); return r.status, r.read()[:4000].decode('utf-8', 'replace')
    except urllib.error.HTTPError as e:
        return e.code, e.read()[:4000].decode('utf-8', 'replace')
rows = []
for p in sorted(docs):
    s1, _ = get('https://pro.coinmarketcap.com' + p)
    s2, b2 = get('https://pro-api.coinmarketcap.com' + p)
    try: j = json.loads(b2); conf = 'configured' if j.get('accepts') else ('not configured' if 'not configured' in j.get('error', '') else j.get('error', ''))
    except Exception: conf = 'non-json'
    rows.append((p, s1, s2, conf))
    print(f'{p}\tdocumented host pro.coinmarketcap.com: {s1}\tpro-api: {s2} {conf}')
print(datetime.datetime.now(datetime.UTC).replace(tzinfo=None).isoformat() + 'Z', 'paths', len(rows), 'documented-host 404:', sum(r[1] == 404 for r in rows), 'pro-api configured:', sum(r[3] == 'configured' for r in rows), 'pro-api not configured:', sum(r[3] == 'not configured' for r in rows))
