from driver46 import *
r=EXPS/'innovation2-b3-baselines-wave44/raw/check/test1'
res=Resident();pool=Ordered(3);dec=core.SLICES(relax_model='none')
try:
    for j in ['1','3']:
        x,opt=pickle.loads((r/j/'input.pkl').read_bytes());v=[]
        for a in ['A1','A2','A3','A5']:
            for pr in ['native','hard']:
                if pr=='native':ans,m,_,_=solve(dec.func,x,opt,dec,a,pool,RAW,j,resident=res)
                else:ans,m=hard(dec.func,x,opt,dec,a,pool,RAW,j,res)
                if a!='A2':v.append((m['states'],m['objective_sha'],m['x_end'],m['final_grad'],m['physical']))
                print(j,a,pr,m['physical'],m['states'][:10],flush=True)
        assert len(set(v))==1
finally:pool.close()
