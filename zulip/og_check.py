#!/usr/bin/env python3
"""From zulip-pages.csv: pages whose og:url differs from their canonical / final URL, and where og:url points."""
import csv, collections, urllib.parse, sys
rows = list(csv.DictReader(open(sys.argv[1] if len(sys.argv) > 1 else 'zulip-pages.csv')))
ok = [r for r in rows if r['status'] == '200']
hosts = collections.Counter(urllib.parse.urlsplit(r['og_url']).netloc or '(none)' for r in ok)
mism = [r for r in ok if r['og_url'] and r['canonical'] and r['og_url'] != r['canonical']]
nocan = [r for r in ok if not r['canonical']]
print('pages 200:', len(ok), 'of', len(rows))
print('og:url hosts:', dict(hosts))
print('og:url != canonical:', len(mism), '| pages without canonical:', len(nocan))
for r in mism[:5]: print('  ', r['url'], 'og:', r['og_url'], 'canonical:', r['canonical'])
