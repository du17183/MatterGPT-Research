"""Post hoc finite-table envelope, never an online policy or a claimed gain."""
import json,csv
from pathlib import Path
a=Path(__file__).resolve().parents[1]/'raw'
out={}
for scope,m in [('panels',2),('rounds',1)]:
 data=list(csv.DictReader((a/f'{scope}.csv').open()))
 ts={n:sum(float(t[n]) for t in data)*m for n in ('S0','S1','S2','S3')}
 picked=[min((float(r[n]),n) for n in ts) for r in data]
 best=min(ts,key=ts.get)
 oracle=sum(v for v,n in picked)*m
 out[scope]=dict(static_seconds=ts,best_static=best,oracle_seconds=oracle,over_best_static_pct=100*(ts[best]/oracle-1),over_S0_pct=100*(ts['S0']/oracle-1),
  rows=[dict(block=r['block'],k=r.get('k'),min_arm=n,seconds=v) for r,(v,n) in zip(data,picked)])
(a/'hindsight.json').write_text(json.dumps(out,indent=1)+'\n')
print('observed four-arm table, hindsight percent above best fixed',[(s,q['over_best_static_pct']) for s,q in out.items()])
