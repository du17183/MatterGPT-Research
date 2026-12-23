from compare45 import *
from pathlib import Path
from weakref import ref
import threading
ref44=EXPS/'innovation2-b3-baselines-wave44'
dir_=RAW/'precheck';dir_.mkdir(exist_ok=True)
out=[]
res=Resident();dec=core.SLICES(relax_model='none')
assert res.driver().__code__ is run_fit.__code__ and res.init.__code__ is Kernel.__init__.__code__
def blocked():
    try:
        with res.lease():pass
    except RuntimeError:return True
    return False
def poll():
    assert blocked()
    out.append(dict(off_thread='refused'))
t=threading.Thread(target=poll);t.start();t.join()
assert len(out)==1
try:
    with res.lease():
        assert blocked()
        res.pair[1].get_coordinates=lambda a:0
        raise ValueError('injected')
except ValueError:assert res.clean()
for j in [1,0,3,1]:
    x,opt=pickle.loads((ref44/f'raw/check/test1/{j}/input.pkl').read_bytes())
    def probe():
        with res.lease():
            q=res.kernel(Context(opt['args']))
            assert q.plain is res.pair[0] and q.ordered is res.pair[1]
            return ref(q.c)
    weak=probe();assert weak() is None and res.clean()
    m={}
    for a in ['A0','A3','A5']:
        _,v,arr,state=solve(dec.func,x,opt,dec,a,None,dir_,'precheck',resident=res)
        m[a]={k:v[k] for k in ('physical','objective_sha','states','gradient_sha','point_sha','x_end','final_grad','task','warn','nit','f_sha')}
    assert m['A3']==m['A0']==m['A5']
    assert gc.isenabled() and res.clean()
    print(j,m['A5']['physical'],flush=True)
    out.append(dict(historical=j,arms=m,detached=weak() is None))
save(dir_/'checks.json',dict(startup=res.startup,checks=out,clean=res.clean(),calls=res.runs))
