from base13 import *
import warnings,io,logging
from contextlib import redirect_stdout,redirect_stderr
warnings.filterwarnings('ignore')
sys.path.insert(0,str(E/'innovation2-wave8/src'))
from grammar_snapshot import original
g,_=original(E.parent,REF)
sys.path.insert(0,str(E/'innovation2-graph-edit-wave41/src'))
from periodic import c2,structure
def classify(pair):
 h,s=pair
 assert sha(s)==h
 atoms,ed=unpack(s); n=len(atoms)
 gg,lift,di=exact(n,ed)
 cc=len(gg);typ=kind(cc,di);w=s.split()
 prior=structure(w)
 lb=cc-1+3-di.count(1);ranklb=cc-1+3-len(di);left=415-len(w)
 b=io.StringIO();logging.basicConfig(stream=b,force=True,level=logging.ERROR)
 with redirect_stdout(b),redirect_stderr(b):native=g.native(s)
 log=b.getvalue().lower()
 return dict(sha=h,kind=typ,n=n,m=len(ed),components=cc,rank=len(di),pooled=di,index=math.prod(di) if len(di)==3 else 0,lift=lift,per_component_smith=[z['smith_invariants'] for z in gg],route_cc=prior[1],route_rank=prior[2],c2=int(c2(s)),forced=int(c2(s,True)),native=int(native),log_lattice=int('obtain the lattice basis' in log),log_cocycle=int('independent cocycle basis' in log),tokens=len(w)+1,left=left,need_edges=lb,rank_need_edges=ranklb,impossible=int(left<3*lb+1),rank_impossible=int(left<3*ranklb+1))
if __name__=='__main__':
 ss=read(R/'sequences.json')
 data=[]
 with ProcessPoolExecutor(10) as pool:
  for i,x in enumerate(pool.map(classify,ss.items(),chunksize=16)):
   data.append(x)
   if i%2000==0:print(i)
 save(D/'graphs.csv',data)
 print(Counter((x['native'],x['kind'],x['c2'],x['forced'],x['log_lattice'],x['impossible']) for x in data))
