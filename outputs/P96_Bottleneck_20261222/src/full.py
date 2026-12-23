from dev import *
import gc,resource,traceback
assert sorted(os.sched_getaffinity(0))==[2,4,6,12]
dev=list(csv.DictReader(open('raw/development.csv')))
assert len(dev)==288 and all(int(r['match']) and not int(r['fallback']) for r in dev)
rows=read(D/'config/roster.json');jobs=read(D/'config/order.json')
assert len(rows)==18 and len(jobs)==360
assert not set(r['id'] for r in rows)&set(r['id'] for r in dev)
root=D/'raw/trial';root.mkdir()
t=clock();backend=start(root/'init');dec=backend.geometry.original.DECODER;cache=Shared()
libs=threadpool_info()
assert all(q['num_threads']==1 for q in libs)
save(root/'startup.json',dict(seconds=clock()-t,objects=cache.startup,libs=libs,cores=sorted(os.sched_getaffinity(0)),software=[sys.version,np.__version__,scipy.__version__]))
saved=core.run_gfnff_helper
def observe(nbf,*a,**kw):
 data=saved(nbf,*a,**kw);items.append((nbf,data));return data
core.run_gfnff_helper=observe
def usage():
 u=resource.getrusage(resource.RUSAGE_CHILDREN);return process_time(),u.ru_utime+u.ru_stime
for j,job in enumerate(jobs):
 row=rows[job['i']];a=job['arm'];pr=job['protocol'];uid=row['id']
 p=root/f'{j:04}_{pr}_{a}_{uid}';p.mkdir()
 fits=[];items=[]
 def hook(fn,x,**opt):
  sig=inputsign(x,opt);ans,h=solve47('B',pr,dec,x,opt,None,cache,p,uid)
  fits.append(h|dict(signature=sig))
  return ans
 before=usage();t=clock()
 begin(name.index(a))
 try:r=execute(backend,row,p,hook)
 except Exception:r=dict(status='ERROR',reason=traceback.format_exc())
 stats=finish()
 t1=clock();after=usage();parent,child=[v-u for v,u in zip(after,before)]
 ci=p/'structures/0000.cif'
 if items and not (root/(uid+'.nbf')).exists():(root/(uid+'.nbf')).write_text(items[0][0])
 save(p/'receipt.json',dict(**job,idx=j,id=uid,band=row['band'],seed=row['seed'],wall=t1-t,core_s=parent+child,parent_s=parent,child_s=child,stage2=fits,ring=stats,nbf=[sha(n.encode()) for n,v in items],output=[signature(v) for n,v in items],cif=sha(ci.read_bytes()) if ci.exists() else None,result=r,clean=cache.clean(),gc=gc.isenabled()))
 print(j,uid,pr,a,r['status'],round(t1-t,5),stats['calls'],stats['fallback'],stats['ns'],flush=True)
 assert cache.clean() and gc.isenabled()
 if pr=='hard':assert all(h['physical']<=15000 for h in fits)
