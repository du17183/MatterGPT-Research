"""CPU replay from original grammar and original native SLICES. No repairs."""
from paths14 import *
from contextlib import redirect_stdout,redirect_stderr
import io,warnings,logging
warnings.filterwarnings("ignore");logging.disable(logging.CRITICAL)
sys.path.insert(0,str(E/'innovation2-wave8/src'))
from grammar_snapshot import original
g,stamps=original(E.parent,REF)
assert stamps==snap['stamps']
sys.path.insert(0,str(E/'innovation2-graph-edit-wave41/src'))
from periodic import c2
from concurrent.futures import ProcessPoolExecutor
def check(arg):
 a,block,k,i,pr,raw=arg
 s=pr['slices'];w=s.split();l=next(j for j,u in enumerate(w) if u.isdecimal())
 assert w[:l]==raw.split()[:-1]
 n=sum(t in EL for t in w[:l]);assert (len(w)-l)%3==0
 ed=[];active=set()
 for j in range(l,len(w),3):
  u,v,t=int(w[j]),int(w[j+1]),LABELS.index(w[j+2])
  assert 0<=u<n and 0<=v<n
  active.update([u,v]);ed.append(norm(u,v,t))
 badself=any(x==y and z==13 for x,y,z in ed)
 dup=len(ed)-len(set(ed));miss=n-len(active)
 assert bool(pr['raw_valid'])==bool(not (badself or dup or miss))
 ok=c2(s) and pr['status']=='EOS'
 with redirect_stderr(io.StringIO()),redirect_stdout(io.StringIO()):native=bool(g.native(s))
 assert ok==pr['c2'] and native==pr['native_bool'] and (ok and native)==pr['native_parse']
 groups=Counter((x,y) for x,y,z in set(ed))
 if a!='A0':assert decode(w[:l-n],w[l-n:l],encode(s)[2])==s
 return dict(arm=a,block=block,k=k,i=i,j=pr['draw'],n=n,edges=len(ed),duplicate_slots=dup,missing=miss,selfzero=int(badself),multi_pairs=sum(v>1 for v in groups.values()),selfloops=sum(x==y for x,y,z in set(ed)),passed=int(ok and native),components=pr['components'],rank=pr['winding_rank'])
if __name__=='__main__':
 jobs=[]
 for line in (C/'schedule.txt').read_text().splitlines():
  block,k,seed,tape,a=line.split();dest=R/f'live-{block}-{k}-{a}-generate'
  for i,t in enumerate(read(C/f'roster-{block}.json')):
   for r in read(dest/f'proposal-ledger/{i:03d}.json')['proposals']:jobs.append((a,block,k,i,r,t['raw']))
 with ProcessPoolExecutor(6) as pool:xs=list(pool.map(check,jobs,chunksize=10))
 assert len(xs)==1728
 dumpcsv(B/'results/replay.csv',xs)
 for arm in read(C/'protocol.json')['live']:
  xx=[x for x in xs if x['arm']==arm]
  print(arm,len(xx),{k:sum(x[k]>0 for x in xx) for k in ['duplicate_slots','missing','selfzero','multi_pairs','selfloops','passed']},'edges',sum(x['edges'] for x in xx))
