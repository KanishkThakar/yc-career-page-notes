import urllib.request,urllib.parse,sys
class N(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a,**k): return None
op=urllib.request.build_opener(N)
URLS=["http://courtsdesk.com/","http://www.courtsdesk.com/","https://courtsdesk.com/","https://www.courtsdesk.com/","http://courtsdesk.com/users/sign_in","http://www.courtsdesk.com/users/sign_in"]
def hops(u):
    out=[]
    for _ in range(6):
        try: r=op.open(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=20); s,h=r.status,r.headers
        except urllib.error.HTTPError as e: s,h=e.code,e.headers
        out.append((s,u)); loc=h.get('Location')
        if s in (301,302,307,308) and loc: u=urllib.parse.urljoin(u,loc); continue
        return out
    return out
p=f=0
for u in URLS:
    ch=hops(u); plain=[x for s,x in ch[1:] if x.startswith('http://')] + ([ch[-1][1]] if ch[-1][1].startswith('http://') and ch[-1][0]==200 else [])
    ok=not plain
    p+=ok; f+=not ok
    print(('PASS ' if ok else 'FAIL ')+u+'  '+' -> '.join(f'{s} {x}' for s,x in ch))
print(f'pass {p}, fail {f}')
