import urllib.request,re,sys,datetime
urls=[l.strip() for l in open('wwwurls.txt') if l.strip()]
bad=0
for u in urls:
    t=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0 (passive check)'}),timeout=30).read().decode('utf-8','replace')
    c=re.search(r'<link rel="canonical" href="([^"]+)"',t); o=re.search(r'<meta property="og:url" content="([^"]+)"',t)
    c=c.group(1) if c else ''; o=o.group(1) if o else ''
    ok=c.startswith('https://www.airfordable.com/'); bad+= not ok
    print(('PASS' if ok else 'FAIL'),u,'canonical=',c,'og:url=',o)
print(datetime.datetime.now(datetime.UTC).isoformat(),'pages',len(urls),'pass',len(urls)-bad,'fail',bad)
