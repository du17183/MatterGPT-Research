from solver import *
from reference65 import matcher,pair,THRESHOLD
from pymatgen.core import Structure
import pandas as pd
root=D0/'raw/new'
jobs=read(D0/'config/order.json');roster=read(D0/'config/roster.json')
partial='--partial' in sys.argv
store={}
for f in sorted(root.glob('0*/receipt.json')):
 r=read(f);j=r['idx']
 assert all(r[k]==v for k,v in jobs[j].items())
 assert r['id']==roster[r['i']]['id'] and r['seed']==roster[r['i']]['seed']
 assert r['clean'] and r['gc']
 store[r['i'],r['protocol'],r['rep'],r['arm']]=(r,f.parent/'structures/0000.cif')
if not partial:assert len(store)==len(jobs)
def sh(f):return hashlib.sha256(f.read_bytes()).hexdigest() if f.is_file() else None
mt=matcher()
pairs={}
def same(f,g):
 a,b=sh(f),sh(g)
 if a is None or b is None:return None,None
 if a==b:return 1,0
 if (a,b) not in pairs:
  ok,asym=pair(mt,Structure.from_file(f),Structure.from_file(g))
  pairs[a,b]=int(ok),int(asym)
 return pairs[a,b]
records=[]
for (i,pr,rep,arm),(r,f) in store.items():
 if (i,pr,rep,'B') not in store:continue
 b,ref=store[i,pr,rep,'B'];st=r['stage2'];t=b['stage2']
 sameinput=bool(st and t and [k['signature'] for k in t]==[k['signature'] for k in st])
 if pr=='hard':
  assert all(k['physical']<=15000 and k['physical']==(k['signature']['d']+1)*k['fg'] for k in st)
 errors=[k for k in keys if [h.get(k) for h in st]!=[h.get(k) for h in t]] if arm!='TRF' else []
 match,asy=same(f,ref)
 if f.is_file():assert r['result']['status']=='UNIQUE_CIF'
 rec={k:r[k] for k in 'idx i rep protocol arm id band seed wall_s core_s parent_s child_s'.split()}
 rec.update(panel='N18',status=r['result']['status'],equal_status=int(r['result']['status']==b['result']['status']),entered=len(st),sameinput=int(sameinput),exact=int(sameinput and not errors) if st and t and arm!='TRF' else None,differ='|'.join(errors),solve_s=sum(h['elapsed_s'] for h in st),solve_core_s=sum(h['core_s'] for h in st),cif=sh(f),ref_cif=sh(ref),match=match,asym=asy,equal_cif=int(sh(f)==sh(ref)) if f.is_file() and ref.is_file() else None,folder=str(f.parent.parent.relative_to(D0)))
 if st:
  rec.update({k:st[0].get(k) for k in keys+['objective','clipped','fallback','fun','jac','first_pass']})
  if sameinput:rec.update(objective_diff=st[0]['objective']-t[0]['objective'],same_x=int(st[0]['x_end']==t[0]['x_end']))
 records.append(rec)
v=pd.DataFrame(records)
tbl=v.groupby(['protocol','arm']).agg(jobs=('id','size'),has_fit=('entered','sum'),same_in=('sameinput','sum'),exact=('exact','sum'),same_status=('equal_status','sum'),CIF=('cif','count'),bytes=('equal_cif','sum'),struct=('match','sum'),same_x=('same_x','sum'),fallback=('fallback','sum'),denied=('denied','sum'),max_eval=('physical','max'))
print(THRESHOLD);print(tbl.to_string())
print('different or failures',v[(v.equal_status==0)|(v.exact==0)|(v.match!=1)|(v.entered!=1)].groupby(['protocol','arm','id','status']).size().to_string()[:1700])
if not partial:
 v.to_csv('raw/new.csv',index=False)
 tbl.to_csv('results/new_check.csv')
 v.groupby(['protocol','id','arm']).agg(cif_versions=('cif','nunique'),distinct_states=('states','nunique'),status_count=('status','nunique'),exact=('exact','sum'),n=('idx','size')).to_csv('results/repeats.csv')
