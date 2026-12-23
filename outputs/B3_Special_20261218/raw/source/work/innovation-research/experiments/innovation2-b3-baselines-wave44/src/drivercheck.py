from compare44 import *
q=Ordered(3)
for k in [0,1]:
    x,o=pickle.loads((RAW/'check/test1'/str(k)/'input.pkl').read_bytes())
    for a in ('A0','A1','A2','A3'):
        try:
            dec=core.SLICES(relax_model='none')
            _,m,_,_=solve(dec.func,x,o,dec,a,q,RAW,'diag')
            print(k,a,m['physical'],m['nfev'],m['states'][:12],m['gradient_sha'][:12],flush=True)
        except Exception:
            import traceback
            traceback.print_exc()
q.close()
