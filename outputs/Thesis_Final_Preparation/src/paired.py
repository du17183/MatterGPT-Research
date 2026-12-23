from pathlib import Path
import os,sys,csv,json
import numpy as np
import analyze116_aligned as f
def load(p):return json.loads(Path(p).read_bytes())
def write(path,x):
 with open(path,'w',newline='') as h:
  w=csv.DictWriter(h,fieldnames=list(x[0]));w.writeheader();w.writerows(x)
def run(new):
 f.M,f.D=(Path('config'),Path('raw')) if new else (Path('raw/P116/manifests'),Path('raw/P116/data'))
 p='results/'+('new' if new else 'old')
 pools,ix=f.paired('test')
 a,b,c,_=f.select(pools)
 write(p+'_pools.csv',a);write(p+'_selected.csv',b);write(p+'_ledger.csv',c)
 vals=f.estimates(a,b,sorted({x['target'] for x in a}),[9301,9302,9303])
 Path(p+'_effects.json').write_text(json.dumps(vals,ensure_ascii=False,indent=1))
 z={r['id']:r for pool in load(f.D/'test/pools.json') for r in pool['rows']}
 data={}
 for r in load(f.D/'test/evaluation/work/endpoint_records.json'):
  i=r['record_id'];g=r['geometry'];q=z[i];assert r['token_ids']==ix[i]['token_ids']
  data[i]=(r,dict(terminal=r['terminal'],tokens=r['logical_tokens'],**{k:q[k] for k in 'native parsed relax geometry_status valid composition_match e3 eform gap eform_hit gap_hit joint'.split()},cif=g['cif_sha256'],structure=g['structure_sha256']))
 write(p+'_endpoints.csv',[dict(id=i,**q) for i,(r,q) in data.items()])
 print(len(data),[v for v in vals if v['metric']=='valid' and v['contrast']=='C2−C0'][0])
 return data
base=run(False)
if len(sys.argv)>1:
 cur=run(True)
 rows=[]
 for i,(r,q) in cur.items():
  u,v=base[i]
  for k in 'condition prompt tape_sha256 sampling_seed reconstruction_seed rng target_id training_seed'.split():assert r[k]==u[k],(i,k)
  x,y=u['token_ids'],r['token_ids']
  rows.append(dict(record_id=i,category='C',target=r['target_id'],seed=r['training_seed'],draw=r['draw_index'],policy=r['policy'],sampling_seed=r['sampling_seed'],reconstruction_seed=r['reconstruction_seed'],token_equal=x==y,slices_equal=u['slices']==r['slices'],prefix_n=next((j for j,(a,b) in enumerate(zip(x,y)) if a!=b),min(len(x),len(y))),both_cif=bool(q['cif'] and v['cif']),cif_equal=bool(q['cif'] and q['cif']==v['cif']),**{'old_'+k:t for k,t in v.items()},**{'new_'+k:t for k,t in q.items()}))
 assert len(rows)==576
 write('Thesis_04_C2_Reproduction.csv',rows)
