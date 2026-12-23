"""Independent replay of archived P102 on all three source views and direct B3 inputs."""
from base13 import *
from functools import lru_cache
from math import prod
import base13
base13.lru_cache=lru_cache;base13.Z=(0,0,0);base13.prod=prod
loadsrc('P102_*/src/periodic_graph_analysis.py','VoltageForest sum3 diff3 neg smith groups_for')
from base13 import VoltageForest,groups_for
def evaluate(s):
 a,e=unpack(s); v=VoltageForest(len(a))
 for u,w,*t in e:v.add(u,w,tuple(t))
 return sorted(k['smith'] for k in groups_for(v))
def source(r):
 tests=[evaluate(textof(v)) for v in r['views']]
 assert tests[0]==tests[1]==tests[2]
 return r['group'],tests[0]
def graph(z):
 h,s=z;return h,evaluate(s)
def rationaltest(z):
 from sources import g, Net,rational
 import logging,io
 from contextlib import redirect_stdout,redirect_stderr
 h,s=z
 logging.disable(logging.CRITICAL);buf=io.StringIO()
 with redirect_stdout(buf),redirect_stderr(buf):
  assert g.native(s)
  x,v=g.parser.convert_graph()
  net=Net(x,dim=3);net.voltage=v;net.simple_cycle_basis()
  assert net.get_lattice_basis()==-1
  item=rational(net)
 return dict(sha=h,**item)
if __name__=='__main__':
 iso={z['group']:z for z in rows(D/'attribution.csv')}
 gs={z['sha']:z for z in rows(D/'graphs.csv')}
 seq=read(R/'sequences.json')
 with ProcessPoolExecutor(10) as pool:
  out=[]
  for k,x in pool.map(source,lines(T/'data/views.jsonl'),chunksize=48):
   assert x==(sorted(json.loads(iso[k]['per_component_smith'])) if k in iso else [[1,1,1]])
   out.append(dict(group=k,smith=x,matching_views=3))
  save(D/'P102_sources.csv',out)
  print('source groups',len(out))
  n=0
  for h,x in pool.map(graph,seq.items(),chunksize=48):
   assert x==sorted(json.loads(gs[h]['per_component_smith']));n+=1
  print('generated',n)
 base13.smith=smith
 from sources import g
 with ProcessPoolExecutor(6) as pool:
  q=[(h,seq[h]) for h,r in gs.items() if r['kind']=='unit' and r['log_lattice']=='1']
  with (R/'generated_certificates.jsonl').open('w') as f:
   results=Counter()
   for x in pool.map(rationaltest,q,chunksize=4):
    print(json.dumps(x),file=f);results[tuple(x['smith']),x['exact_scan']]+=1
 print(results)
