from pathlib import Path
import csv,json,ast,hashlib,collections,re
B=Path(__file__).resolve().parents[1];E=B.parent;H=B/'history'
def save(name,data):
 (H/name).write_text(json.dumps(data,ensure_ascii=False,indent=1))
def csvw(name,rr):
 with (H/name).open('w') as f:
  w=csv.DictWriter(f,fieldnames=rr[0]);w.writeheader();w.writerows(rr)
read=lambda p:json.loads(p.read_bytes())
files=[];scripts=[];reports=[];raw=[];runs=[];cat=[];rows=[]
for i in range(1,48):
 d=E/f'innovation2-cross-wave{i}' if i<=40 else next(E.glob(f'innovation2-*-wave{i}'))
 pre=f'W{i:02d}';dd={}
 for p in sorted(d.rglob('*')):
  if not p.is_file() or '__pycache__' in p.parts or 'env' in p.relative_to(d).parts or (i>=40 and (p.name.endswith('.gz') or p.stat().st_size>40000000)):continue
  rel=str(p.relative_to(E));b=p.read_bytes()
  files.append(dict(wave=pre,path=rel,bytes=len(b),sha256=hashlib.sha256(b).hexdigest()))
  if p.suffix=='.py':
   try:
    t=ast.parse(b);defs=[x.name for x in ast.walk(t) if isinstance(x,(ast.FunctionDef,ast.ClassDef))]
    func=collections.Counter(ast.unparse(x.func)[:75] for x in ast.walk(t) if isinstance(x,ast.Call))
    scripts.append(dict(wave=pre,path=rel,functions=' '.join(defs),calls=str(func.most_common(20)),cuda='cuda' in b.decode()))
   except Exception as err:scripts.append(dict(wave=pre,path=rel,functions=str(err),calls='',cuda='UNKNOWN'))
  if p.suffix=='.md':
   s=b.decode(errors='replace')
   if p.name in ['Search_50.md','Mechanism_Screen.md']:
    for l in s.splitlines():
     if l.startswith('|') and re.search(r'\d',l.split('|')[1]):
      cat.append(dict(wave=pre,line=l,path=rel))
   else:
    reports.append(dict(wave=pre,path=rel,title=s.split('\n')[0],evidence=[l for l in s.splitlines() if re.search('STOP|通过|门槛|上界|核验|独立|GO|复验',l)][:15]))
    if 'reports' in p.parts:dd[p.name]=s
  if p.suffix=='.json' and 'raw' in p.parts:
   try:q=json.loads(b)
   except Exception:continue
   if p.parent==d/'raw':
    desc={k:str(v)[:800] for k,v in q.items() if k in ('gate','counts','pooled','decision','total','pass','best','summary','results','metrics')} if type(q)==dict else {}
    raw.append(dict(wave=pre,path=rel,count=len(q) if isinstance(q,(list,dict)) else 1,keys=list(q)[:24] if type(q)==dict else [],summary=desc))
   if p.name=='runtime.json' and isinstance(q,dict) and 'pool_count' in q:
    runs.append(dict(wave=pre,path=rel,arm=q.get('arm'),wall=q.get('end',0)-q.get('start',0),pools=q['pool_count'],workers=q['workers'],published=len(list(p.parent.glob('pool_*/pipeline_result.json')))))
 if i>39:continue
 f=next((k for k in ['Decision.md','Formal_Decision.md','Trigger_Decision.md','First_Departure.md'] if k in dd),next(k for k in dd if k not in ('Reproduction.md',)))
 doc=dd[f];p=d/'raw/audit-dev.json'
 gate=read(p).get('gate',{}) if p.exists() else {}
 cut=next((l for l in doc.splitlines() if 'STOP' in l or '不放行' in l or '未通过' in l),doc.splitlines()[2])[:155]
 m=[r for r in runs if r['wave']==pre]
 src=[Path(s['path']).stem for s in scripts if s['wave']==pre and Path(s['path']).stem not in ('live','report','audit_live','seal')]
 path=str(d.relative_to(E))
 rows.append(dict(wave=pre,topic=doc.splitlines()[0].strip('# '),path=path,report=f,sources=','.join(src),live_runs=len(m),dev_gate=gate,evidence=cut.replace('|','/')))
csvw('files.csv',files);csvw('code.csv',scripts);csvw('proposals.csv',cat);csvw('runs.csv',runs)
save('raw.json',raw);save('decisions.json',reports);save('waves.json',rows)
print('files,code,proposal rows,runs',len(files),len(scripts),len(cat),len(runs))
print([(v['wave'],v['dev_gate'].get('pass_development')) for v in rows if v['dev_gate'].get('pass_development')])
