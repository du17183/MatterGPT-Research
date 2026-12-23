from variants47 import *
import traceback
def run(lane):
    base=RAW/lane;base.mkdir()
    seal=read(CFG/'seal.json')
    for f,h in seal['files'].items():assert sha((HOME/f).read_bytes())==h,f
    assert sorted(os.sched_getaffinity(0))==seal['cores'][lane] and gc.isenabled()
    pool=Ordered(3)
    try:
        t=clock();back=start(base/'init')
        dec=back.geometry.original.DECODER;init=clock()-t
        s=Shared()
        libs=threadpool_info();assert all(z['num_threads']==1 for z in libs)
        save(base/'boot.json',dict(init=init,pool=pool.startup,objects=s.startup,versions=[sys.version,scipy.__version__,np.__version__],libs=libs,cores=[sorted(os.sched_getaffinity(pid)) for pid in [0]+pool.ids],stamp=time.time()))
        for j,job in enumerate(read(CFG/'plan.json')[lane]):
            i=job['i'];a=job['arm'];pr=job['protocol'];c=CASES[i];name=c['id']
            d=base/f"{j:04}_{a}_{pr}_{name}";d.mkdir();mets=[]
            def hook(fn,x,**opt):
                sig=inputsign(x,opt)
                ans,m=solve47(a,pr,dec,x,opt,pool,s,d,name)
                mets.append(m|dict(signature=sig,same=all(v==c['identity'][k] for k,v in sig.items())))
                return ans
            before=pool.snapshot() if a=='W' else []
            stamp=time.time();load=os.getloadavg()
            t=clock();cpu0=snap()
            try:r=execute(back,c,d,hook)
            except Exception:r=dict(status='DRIVER_EXCEPTION',error=traceback.format_exc())
            parent=snap()-cpu0;elapsed=clock()-t
            after=pool.snapshot() if a=='W' else []
            work=sum(e[1] for e in after)-sum(e[1] for e in before)
            rows=sum(e[2] for e in after)-sum(e[2] for e in before)
            q=dict(**job,lane=lane,index=j,id=name,seed=c['seed'],band=c['band'],stage2=mets,result=r,wall_s=elapsed,parent_s=parent,worker_s=work,core_s=parent+work,worker_rows=rows,stamp=stamp,load=load,clean=s.clean(),gc=gc.isenabled(),leases=s.runs)
            save(d/'receipt.json',q)
            print(j,name,pr,a,r['status'],round(elapsed,4),[(v['same'],v['physical']) for v in mets],flush=True)
        save(base/'done.json',dict(n=j+1,clean=s.clean(),leases=s.runs,stamp=time.time()))
    finally:pool.close()
if __name__=='__main__':run(sys.argv[1])
