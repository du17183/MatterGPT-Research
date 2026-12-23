"""Offline comparison on originals. No truth is passed to the hypothesis generator."""
from common import *
from concurrent.futures import ProcessPoolExecutor
def which(a):
 if a.startswith('iter_'):return 'accepted'
 if a.split('.')[0] in ['base','init','end','iso','net','first','relax']:return 'control'
 return 'history'
def run(args):
 j,i,s,t,acts,arr=args
 memo={};out=[];sk=strict();pk=standard()
 for key,r in zip(acts,arr,strict=True):
  fingerprint=sha(r.tobytes())
  if fingerprint not in memo:
   p=Structure(r[:3],s.species,r[3:]);ok=valid(p)
   if not ok and key!='base':memo[fingerprint]=dict(base,pass_guard=0,backoff=1)
   else:
    a,b=pair(sk,p,t);c,d=pair(pk,p,t)
    memo[fingerprint]=dict(pass_guard=ok,backoff=0,ab=a,ba=b,strict=a*b,cd=c,dc=d,p65=c*d,logerr=abs(np.log(p.volume/t.volume)))
  m=memo[fingerprint]
  if key=='base':base=m
  out.append(dict(wave=j,id=i,action=key,family=which(key),**m))
 return out
if __name__=='__main__':
 assert os.environ['CUDA_VISIBLE_DEVICES']=='';check('locked.sha256');check('options.sha256')
 for j in (45,46):
  tr=np.load(A/f'W{j}_options.npz',allow_pickle=False);keys=load(A/f'W{j}_actions.json')
  jobs=[(j,i,s,t,keys[i],tr[i])for i,s,t in cases(j)]
  with ProcessPoolExecutor(max_workers=10) as pool:
   rows=[]
   for idx,group in enumerate(pool.map(run,jobs)):
    rows.extend(group)
    if idx%12==11:print(j,idx+1,len(rows),flush=True)
  emit(R/f'W{j}_scores.csv',rows)
  print(j,len(rows),sum(r['strict']for r in rows if r['action']=='base'),flush=True)
