"""Build docs.babou.ai/api-reference/openapi.json from Babou's own API reference pages.
Usage: python3 build_spec.py <docs_dir> > openapi.json   (docs_dir = the .md pages listed in llms.txt)"""
import re,sys,json,os
D=sys.argv[1]
PAGES={('post','/assets'):'api-reference_assets_upload.md',('get','/assets/{assetId}'):'api-reference_assets_get.md',
('get','/assets'):'api-reference_assets_list.md',('post','/projects'):'api-reference_projects_create.md',
('get','/projects'):'api-reference_projects_list.md',('get','/projects/{projectId}'):'api-reference_projects_get.md',
('post','/projects/{projectId}/chapters'):'api-reference_chapters_create.md',('get','/projects/{projectId}/chapters'):'api-reference_chapters_list.md',
('get','/projects/{projectId}/chapters/{chapterId}'):'api-reference_chapters_get.md',
('post','/projects/{projectId}/chapters/{chapterId}/prompt'):'api-reference_prompts_submit.md',
('post','/projects/{projectId}/export'):'api-reference_exports_start.md',('get','/projects/{projectId}/export'):'api-reference_exports_status.md'}
T={'string':'string','number':'integer','integer':'integer','boolean':'boolean','object':'object','array':'array','binary':'string'}
FIELD=re.compile(r'^\*\*(.+?)\*\* `([^`]+)`( \*required\*)?(?: \(default: ([^)]+)\))?\s*$')
def section(md,name,stop=r'^#{2,3} '):
    m=re.search(r'^#{2,3} '+name+r'\s*$',md,re.M)
    if not m: return []
    rest=md[m.end():]; e=re.search(stop,rest,re.M); rest=rest[:e.start()] if e else rest
    out=[];lines=[l for l in rest.splitlines()]
    for i,l in enumerate(lines):
        f=FIELD.match(l.strip())
        if f:
            desc=next((x.strip() for x in lines[i+1:] if x.strip()),'')
            out.append({'name':f.group(1).replace('\\_','_'),'type':f.group(2),'required':bool(f.group(3)),'default':f.group(4),'desc':desc})
    return out
def schema(f):
    t=f['type'].split('|')[0].strip(); s={'type':T.get(t,'string'),'description':f['desc']}
    if '|' in f['type'] and 'null' in f['type']: s['type']=[s['type'],'null']
    if t=='binary': s['format']='binary'
    if f['default'] is not None:
        d=f['default']; s['default']= d=='true' if d in('true','false') else (int(d) if d.isdigit() else d)
    m=re.search(r'\((\d+)-(\d+) characters\)',f['desc']) or re.search(r'max (\d+) characters',f['desc'])
    if m and len(m.groups())==2: s['minLength'],s['maxLength']=int(m.group(1)),int(m.group(2))
    elif m: s['maxLength']=int(m.group(1))
    m=re.search(r'format: `([a-z]+)_\[A-Za-z0-9\]\{(\d+)\}`',f['desc'])
    if m: s['pattern']=f'^{m.group(1)}_[A-Za-z0-9]{{{m.group(2)}}}$'
    return s
spec={'openapi':'3.1.0','info':{'title':'Babou API','version':'1.0.0','description':'Generated from the API reference pages at docs.babou.ai.'},
 'servers':[{'url':'https://api.babou.ai/api/v1'}],'security':[{'bearerAuth':[]}],
 'components':{'securitySchemes':{'bearerAuth':{'type':'http','scheme':'bearer','description':'API key, starts with sk-bab-'}}},'paths':{}}
# ID formats documented on response fields, e.g. "format: `prj_[A-Za-z0-9]{21}`"
IDFMT={}
for fn in PAGES.values():
    for pre,n in re.findall(r'format: `([a-z]+)_\[A-Za-z0-9\]\{(\d+)\}`',open(os.path.join(D,fn)).read()): IDFMT[pre]=n
IDPARAM={'projectId':'prj','chapterId':'cht','assetId':'ast'}
for (meth,path),fn in PAGES.items():
    md=open(os.path.join(D,fn)).read()
    title=re.search(r'^# (.+)$',md,re.M).group(1).strip(); summ=re.search(r'^> (?!##|Fetch|Use)(.+)$',md,re.M)
    op={'operationId':re.sub(r'\W','',title[0].lower()+title.title()[1:]),'summary':title,'description':summ.group(1) if summ else '','parameters':[],'responses':{}}
    for f in section(md,'Path Parameters'):
        sc=schema(f); pre=IDPARAM.get(f['name'])
        if pre in IDFMT: sc['pattern']=f'^{pre}_[A-Za-z0-9]{{{IDFMT[pre]}}}$'
        op['parameters'].append({'name':f['name'],'in':'path','required':True,'schema':sc})
    for f in section(md,'Query Parameters'): op['parameters'].append({'name':f['name'],'in':'query','required':f['required'],'schema':schema(f)})
    body=section(md,'Body')
    if body and body[0]['type']=='binary':
        op['requestBody']={'required':True,'content':{'application/octet-stream':{'schema':{'type':'string','format':'binary'}}}}
    elif body:
        op['requestBody']={'required':True,'content':{'application/json':{'schema':{'type':'object','required':[f['name'] for f in body if f['required']],'properties':{f['name']:schema(f) for f in body}}}}}
    resp=section(md,'Response',stop=r'^## ')
    rs={'type':'object','properties':{f['name']:schema(f) for f in resp if ' ' not in f['name']}}
    op['responses']['200']={'description':'Success','content':{'application/json':{'schema':rs}}}
    op['responses']['default']={'description':'Error, see https://docs.babou.ai/api-reference/errors'}
    spec['paths'].setdefault(path,{})[meth]=op
json.dump(spec,sys.stdout,indent=2)
