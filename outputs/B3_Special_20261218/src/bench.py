from imports import *
from time import process_time
import traceback,functools
folder=D/'raw/trial'; folder.mkdir()
assert sorted(os.sched_getaffinity(0))==[2,4,6,12] and scipy.__version__=='1.16.3'
t=clock();backend=start(folder/'init');init=clock()-t
dec=backend.geometry.original.DECODER
cache=Shared()
libs=threadpool_info()
assert all(l['num_threads']==1 for l in libs)
save(folder/'startup.json',dict(seconds=init,objects=cache.startup,libs=libs,cores=sorted(os.sched_getaffinity(0)),software=[sys.version,np.__version__,scipy.__version__]))
def instrument(obj,key,label,measure=False):
 original=getattr(obj,key)
 @functools.wraps(original)
 def timed(*a,**kw):
  t=clock()
  if measure:c=snap()
  try:return original(*a,**kw)
  finally:
   if measure:cost[label+'_core_s']+=snap()-c
   cost[label+'_s']+=clock()-t
   cost[label+'_calls']+=1
 setattr(obj,key,timed)
instrument(core.SLICES,'func','point')
instrument(Kernel,'batch','batch')
for key in ('get_inner_p_target','relax','relax_large_cell1','relax_large_cell2'):
 if hasattr(dec,key):instrument(dec,key,key,True)
def usage():
 u=resource.getrusage(resource.RUSAGE_CHILDREN)
 return process_time(),u.ru_utime+u.ru_stime
cases=read(D/'config/roster.json')
assert len(cases)==12
plan=read(D/'config/order.json');assert len(plan)==144
for j,job in enumerate(plan):
 row=cases[job['i']];a=job['arm'];p=job['protocol'];name=row['id']
 d=folder/f"{j:03}_{a}_{p}_{name}";d.mkdir()
 metrics=[];serialized=[];cost=Counter()
 def hook(fn,x,**opt):
  sig=inputsign(x,opt)
  serialized.append(pickle.dumps((x,opt),protocol=5))
  cpu0=snap()
  ans,m=solve47(a,p,dec,x,opt,None,cache,d,name)
  cost['solver_core_s']+=snap()-cpu0
  metrics.append(m|dict(signature=sig))
  return ans
 before=usage();t=clock()
 try:r=execute(backend,row,d,hook)
 except Exception:r=dict(status='ERROR',detail=traceback.format_exc())
 end=clock();after=usage();parent,child=[v-u for v,u in zip(after,before)]
 if serialized and not (folder/(name+'.pkl')).exists():(folder/(name+'.pkl')).write_bytes(serialized[0])
 save(d/'receipt.json',dict(**job,idx=j,band=row['band'],id=name,seed=row['seed'],begin=t,end=end,wall_s=end-t,core_s=parent+child,parent_s=parent,child_s=child,parts=dict(cost),stage2=metrics,result=r,clean=cache.clean(),gc=gc.isenabled()))
 print(j,a,p,name,r['status'],round(end-t,3),cost['point_calls'],cost['batch_calls'],flush=True)
 assert cache.clean() and gc.isenabled()
