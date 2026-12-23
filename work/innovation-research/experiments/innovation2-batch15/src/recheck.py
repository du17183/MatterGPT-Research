"""New study text recheck. The native method and C2 are unmodified Batch14 dependencies."""
from common15 import *
from replay import c2,g
from contextlib import redirect_stdout,redirect_stderr
from concurrent.futures import ProcessPoolExecutor
import io
def test(args):
 a,b,k,i,p,header=args
 s=p['slices'];w=s.split()
 assert w[:len(header)]==header
 suffix=w[len(header):]
 n=sum(t in EL for t in header)
 nodes=set();edges=set();bad=False
 assert len(suffix)%3==0
 for j in range(0,len(suffix),3):
  l,h,t=int(suffix[j]),int(suffix[j+1]),LABELS.index(suffix[j+2])
  nodes.update([l,h]);ed=norm(l,h,t)
  if ed in edges or (l==h and t==13):bad=True
  edges.add(ed)
 assert p['raw_valid']==(not bad and nodes==set(range(n)))
 ok=c2(s) and p['status']=='EOS'
 with redirect_stdout(io.StringIO()),redirect_stderr(io.StringIO()):native=bool(g.native(s))
 assert ok==p['c2'] and native==p['native_bool'] and (ok and native)==p['native_parse'],args
 return dict(arm=a,block=b,k=k,i=i,target=p['target_id'],j=p['draw'],c2=ok,native=native,missing=n-len(nodes),input_sha=sha(s))
if __name__=='__main__':
 jobs=[]
 for line in (K/'schedule.txt').read_text().splitlines():
  b,k,sd,tape,a=line.split()
  for i,t in enumerate(read(K/f'roster-{b}.json')):
   proposal=read(L/f'live-{b}-{k}-{a}-generate/proposal-ledger/{i:03d}.json')['proposals']
   jobs.extend((a,b,k,i,p,t['raw'].split()[:-1]) for p in proposal)
 with ProcessPoolExecutor(6) as ex:r=list(ex.map(test,jobs,chunksize=8))
 assert len(r)==2880
 dumpcsv(J/'native_replay.csv',r);print('Native + C2 PASS',len(r))
