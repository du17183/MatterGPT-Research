"""Secondary AB/BA sequence. Dedicated native service, without the original B3 arm in its heap."""
from compare45 import *
import random
def main(a,j):
    assert a in ('A1','A5') and j in (0,1)
    launch=float(os.environ['LAUNCH'])
    assert gc.isenabled() and scipy.__version__=='1.16.3'
    assert sorted(os.sched_getaffinity(0))==[2,4,6,12]
    t=clock()
    cases=read(CFG/'locked-inputs.json');block=read(CFG/'block45.json')['blocks'][j]
    home=RAW/'isolated'/(str(j)+'-'+a);home.mkdir(exist_ok=False,parents=True)
    pool=Ordered(3) if a=='A1' else None
    backend=start(home/'init');dec=backend.geometry.original.DECODER
    cache=Resident() if a=='A5' else None
    assert not any(e['num_threads']!=1 for e in threadpool_info())
    prepared=clock()
    rows=[]
    try:
        for i in block:
            r=cases[i];d=home/r['id']
            meta=[]
            def hook(fn,x,**opt):
                sig=inputsign(x,opt)
                assert all(r['identity'][key]==v for key,v in sig.items())
                ans,m,arr,states=solve(fn,x,opt,dec,a,pool,d,r['id'],resident=cache)
                meta.append(m)
                return ans
            start_time=clock();res=execute(backend,r,d,hook);end=clock()
            rows.append(dict(id=r['id'],index=i,stage2=meta,wall_s=end-start_time,cold_elapsed=end-launch,result=res))
            assert gc.isenabled() and (cache is None or cache.clean())
        save(home/'block.json',dict(arm=a,block=j,rows=rows,ready_s=prepared-launch,start_s=prepared-t,
           once_s=pool.startup if pool else cache.startup,from_launch=end-launch,calls=cache and cache.runs,
           rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))
        print(a,j,len(rows),end-launch,flush=True)
    finally:
        if pool:pool.close()
if __name__=='__main__':main(sys.argv[1],int(sys.argv[2]))
