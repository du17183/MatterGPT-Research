from variants47 import *
pool=Ordered(3);dec=core.SLICES(relax_model='none');s=Shared()
try:
    for i in [1,3]:
        x,opt=pickle.loads((EXPS/'innovation2-b3-baselines-wave44/raw/check/test1'/str(i)/'input.pkl').read_bytes())
        for p in ['native','hard']:
            for a in ALL:
                ans,m=solve47(a,p,dec,x,opt,pool,s,RAW,str(i))
                if a=='W':ref=m
                print(i,p,a,m['physical'],m['states'][:10],m['objective_sha'][:10])
                if a not in ('GR','R','M','N'):assert all(ref[k]==m[k] for k in ('physical','states','objective_sha','x_end','final_grad'))
                assert s.clean()
finally:pool.close()
