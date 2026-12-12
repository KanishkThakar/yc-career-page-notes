# Recount og:url problems on the 634 crawled zulip.com pages under the proposed fix.
import csv
rows=[r for r in csv.DictReader(open('../zulip-pages.csv')) if r['status']=='200' and r['og_url']]
NEEDS_CANONICAL={'/jobs/','/apps/','/plans/','/request-demo/'}
def path(u): return '/'+u.split('zulip.com/',1)[1]
bad=lambda og: not og.startswith('https://zulip.com/')
before=sum(bad(r['og_url']) for r in rows)
t_only=sum(bad(r['canonical'] or r['og_url']) for r in rows)
full=sum(bad(r['canonical'] or ('https://zulip.com'+path(r['final']) if path(r['final']) in NEEDS_CANONICAL else r['og_url'])) for r in rows)
print(f'pages with og:url: {len(rows)} | og:url not on zulip.com: before {before} | template fix only {t_only} | template + canonical on 4 views {full}')
