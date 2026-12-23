from solver import *
import gc,resource,traceback
def checkgate():
 data=list(csv.DictReader(open('raw/solver.csv')))
 assert len(data)==4320 and all(r['exact']=='1' for r in data if r['arm']!='TRF')
 for pr in ('native','hard'):
  for rep in range(3):
   sums=Counter()
   for r in data:
    if r['protocol']==pr and int(r['rep'])==rep:sums[r['arm']]+=float(r['wall_s'])
   assert sums['Replay']<min(sums['Slots'],sums['QY'])
checkgate()
def usage():
 r=resource.getrusage(resource.RUSAGE_CHILDREN)
 return process_time(),r.ru_utime+r.ru_stime
folder=D0/'raw/new';folder.mkdir()
assert sorted(os.sched_getaffinity(0))==[2,4,6,12]
t=clock();backend=start(folder/'init');init=clock()-t
dec=backend.geometry.original.DECODER
cache=Shared()
libs=threadpool_info();assert all(l['num_threads']==1 for l in libs)
save(folder/'startup.json',dict(seconds=init,objects=cache.startup,libs=libs,cores=sorted(os.sched_getaffinity(0)),software=[sys.version,np.__version__,scipy.__version__]))
rows=read(D0/'config/roster.json');jobs=read(D0/'config/order.json')
assert len(rows)==18 and len(jobs)==702
for j,job in enumerate(jobs):
 row=rows[job['i']];a=job['arm'];pr=job['protocol'];name=row['id']
 d=folder/f"{j:04}_{a}_{pr}_{name}";d.mkdir()
 metrics=[];serialized=[]
 def hook(fn,x,**opt):
  sig=inputsign(x,opt)
  serialized.append(pickle.dumps((x,opt),protocol=5))
  t0=clock();u0=process_time()
  ans,h=direct(a,pr,dec,x,opt,cache,d,name)
  h.update(core_s=process_time()-u0,elapsed_s=clock()-t0,signature=sig)
  metrics.append(h)
  return ans
 before=usage();t=clock()
 try:r=execute(backend,row,d,hook)
 except Exception:r=dict(status='ERROR',detail=traceback.format_exc())
 end=clock();after=usage();parent,child=[v-u for v,u in zip(after,before)]
 if serialized and not (folder/(name+'.pkl')).exists():(folder/(name+'.pkl')).write_bytes(serialized[0])
 save(d/'receipt.json',dict(**job,idx=j,band=row['band'],id=name,seed=row['seed'],begin=t,end=end,wall_s=end-t,core_s=parent+child,parent_s=parent,child_s=child,stage2=metrics,result=r,clean=cache.clean(),gc=gc.isenabled()))
 print(j,a,pr,name,r['status'],round(end-t,4),len(metrics),flush=True)
 assert cache.clean() and gc.isenabled()
