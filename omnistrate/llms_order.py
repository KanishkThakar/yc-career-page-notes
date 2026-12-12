#!/usr/bin/env python3
"""Compare the order of pages in docs.omnistrate.com/llms.txt with the site's own navigation order."""
import re, urllib.request, urllib.parse, sys, json
UA={'User-Agent':'Mozilla/5.0 (passive check)'}
get=lambda u: urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=30).read().decode('utf-8','replace')
home='https://docs.omnistrate.com/'
nav_html=get(home)
nav=[]
for h in re.findall(r'<a href=("?)([^ >"]+)\1 class="?md-nav__link',nav_html):
    u=urllib.parse.urljoin(home,h[1]).split('#')[0]
    if u.startswith(home) and u not in nav: nav.append(u)
llms=get(home+'llms.txt') if len(sys.argv)<2 else open(sys.argv[1]).read()
sections=[]
for block in re.split(r'\n(?=## )',llms):
    m=re.match(r'## (.+)',block)
    if not m: continue
    urls=[u.replace('index.md','') for u in re.findall(r'\((https://docs\.omnistrate\.com/[^)\s]+)\)',block)]
    titles=re.findall(r'- \[([^\]]+)\]',block)
    sections.append((m.group(1).strip(),urls,titles))
pos={u:i for i,u in enumerate(nav)}
total=out=0; bad_sections=[]
for name,urls,titles in sections:
    known=[u for u in urls if u in pos]
    want=sorted(known,key=pos.get)
    moved=sum(1 for a,b in zip(known,want) if a!=b)
    total+=len(known); out+=moved
    if moved: bad_sections.append((name,moved,len(known),[titles[urls.index(u)] for u in known]))
print('nav pages',len(nav),'| llms sections',len(sections),'| links in nav',total,'| in a different position than nav',out)
for n,m,k,t in bad_sections: print(f'  {n}: {m} of {k} out of nav order -> {t[:8]}')
