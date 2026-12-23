from bridge import *
from collections import Counter
import re,pandas as pd
def details():
 base=Path(os.environ['E'])/'innovation2-contention-ceiling/raw'
 records=[]
 cases=read(Path('raw/generated.json'))
 for r in cases:
   p=base/r['file']
   w=next(x for x in read(p.parents[1]/'pools.json')[0]['rows'] if x['id']==r['id'])
   records.append(dict(id=r['id'],group=r['group'],probe=r['status'],status=w['geometry_status'],probe_file=p.is_file()))
 pd.DataFrame(records).to_csv('results/pool_status.csv',index=False)
 print(Counter(r['status'] for r in records if r['probe']!='EXACT'))
def run():
 orig=pd.read_csv('raw/transfer.csv').groupby('id').checks.first().to_dict()
 for key in sorted(orig):
  x=(Path('raw/gen')/(key+'.nbf')).read_text()
  print('BEGIN',key,flush=True)
  begin(4);result=run_gfnff_helper(x);m=finish()
  assert orig[key]=='/'.join(signature(result)) and not m['fallback']
  print('END',key,flush=True)
def audit():
 data=Path('logs/warning.log').read_text()
 rows=[]
 for key,block in re.findall(r'BEGIN (JVASP-[0-9]+-[0-9]+)\n(.*?)END \1',data,re.S):
  hits=re.findall(r'mismatch\s+(\d+)\s+(\d+)',block)
  rows.append(dict(id=key,n=len(hits),values=str(hits)))
 assert len(rows)==134
 v=pd.DataFrame(rows);v.to_csv('results/warnings.csv',index=False)
 print(len(rows),v.n.sum(),v.n.gt(0).sum())
 h=lambda t:re.findall(r'mismatch\s+(\d+)\s+(\d+)',t)
 print('same multiplicities',Counter(h(data)*4)==Counter(h(Path('logs/transfer.log').read_text())))
 details()
if __name__=='__main__':(run if sys.argv[1]=='run' else audit)()
