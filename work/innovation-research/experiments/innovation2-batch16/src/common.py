import sys,os,csv,json,gzip,math,hashlib,statistics
from pathlib import Path
from itertools import combinations
from collections import Counter,defaultdict
import numpy as np
B=Path(__file__).resolve().parents[1]
R=B/'results';D=B/'raw'
sys.path.insert(0,str(D/'frozen'))
from select111 import take,measure
from io111 import emit,read,rows as csvs
plan=read(B/'config/plan.json')
assert hashlib.sha256((B/'config/plan.json').read_bytes()).hexdigest()==(B/'logs/precheck.sha256').read_text().split()[0]
assert read(D/'P111/validation_lock.json')['lam']==plan['MMR_lambda_P111']==0.5
def eligible(r):
 return r['valid'] and r['score'] is not None and r['fingerprint'] and r['P0_error']<=.35
def pools(n):
 src=D/f'P{n}'
 refs=csvs(src/'selected_by_target_seed.csv')
 ref={}
 for x in refs:
  for i in json.loads(x['selected_ids']):ref[i]=(int(x['seed']),x['target'],x['composition'])
 ts={x['target_id']:x['category'] for x in read(src/'targets.json')} if n==116 else {}
 data=read(src/'pools.json') if n==116 else json.load(gzip.open(src/'pools.json.gz'))
 known=set()
 for p in data:
  t=p.get('target',p.get('target_id'));dec=p.get('decode',p.get('policy'))
  s,tt,comp={ref[r['id']] for r in p['rows'] if r['id'] in ref}.pop()
  assert s in plan['seeds'] and t==tt and len(p['rows'])==8 and (s,t,dec) not in known
  known.add((s,t,dec))
  yield p,dict(cohort=f'P{n}',decode=dec,target=t,composition=comp,seed=s,pool_seed=p['seed'],stratum=ts.get(t,'legacy'))
 assert len(known)=={115:624,116:768}[n]
def mean(xs):
 x=[i for i in xs if i is not None and i!='']
 return float(np.mean(x)) if x else None
quality=['valid','eform_hit','gap_hit','joint']
metrics=quality+['geometry','unique_ratio']
def save(name,x):
 (R/name).write_text(json.dumps(x,indent=2,ensure_ascii=False,allow_nan=False)+'\n')
