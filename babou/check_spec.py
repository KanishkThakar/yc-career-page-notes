"""Check that the OpenAPI spec linked from llms.txt describes the endpoints the API reference documents.
Usage: python3 check_spec.py [spec_path_or_url]   (default: the spec linked in https://docs.babou.ai/llms.txt)"""
import re,sys,json,urllib.request
def get(u): return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'spec-check'}),timeout=30).read().decode()
llms=get('https://docs.babou.ai/llms.txt')
overview=get('https://docs.babou.ai/api-reference/overview.md')
documented={(m.lower(),p) for m,p in re.findall(r'`(GET|POST|PUT|PATCH|DELETE) /api/v1(/[^`\s]*)`',overview)}
src=sys.argv[1] if len(sys.argv)>1 else re.search(r'\[openapi\]\((https://[^)]+)\)',llms).group(1)
spec=json.loads(get(src) if src.startswith('http') else open(src).read())
ops={(m,p) for p,v in spec.get('paths',{}).items() for m in v if m in('get','post','put','patch','delete')}
servers=[s['url'] for s in spec.get('servers',[])]
checks=[('server is https://api.babou.ai/api/v1','https://api.babou.ai/api/v1' in servers,servers),
        ('title names Babou','babou' in spec.get('info',{}).get('title','').lower(),spec.get('info',{}).get('title'))]
for m,p in sorted(documented,key=lambda x:(x[1],x[0])): checks.append((f'{m.upper()} {p} in spec',(m,p) in ops,''))
for m,p in sorted(ops-documented): checks.append((f'{m.upper()} {p} is documented',False,'in spec, not in docs'))
ok=0
for name,res,info in checks:
    print(('PASS ' if res else 'FAIL ')+name+(f'  ({info})' if info and not res else '')); ok+=res
print(f'\nspec: {src}\npass {ok}, fail {len(checks)-ok}')
sys.exit(0 if ok==len(checks) else 1)
