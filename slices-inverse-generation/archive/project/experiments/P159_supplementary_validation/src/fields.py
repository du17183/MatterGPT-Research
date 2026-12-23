from time import perf_counter
import torch,numpy as np
from fit import second_state,third_state
from codecs153 import TOKENS,WINDOW
from encoding159 import advance
from sample_codec153 import sample

def order_132(m,hidden,first,width,sub,states,rows,masks,tapes,device):
    """Predict u,n,v internally; the original C2 commits u,v,n transactionally."""
    h=m.substate(hidden,first,1)
    zn=m.distribution(h,width).cpu().numpy()
    assert np.isfinite(zn).all()
    legal={}
    image={}
    zv_ids=[]
    for k,j in enumerate(sub):
        current=states[j]
        idx=len(rows[j])
        vals={}
        for v in masks.allowed_ids(current,WINDOW-idx-1):
            q=advance(current,masks,[v],WINDOW-idx-1)
            if q is None:continue
            for n in masks.allowed_ids(q,WINDOW-idx-2):
                vals.setdefault(n,[]).append(v)
        if vals:
            n=sample(zn[k],list(vals),float(tapes[j][idx+2]))
            legal[j]=vals[n]
            image[j]=n
            zv_ids.append(k)
    result={}
    if zv_ids:
        zz=m.distribution(m.substate(h[zv_ids],torch.as_tensor([image[sub[l]] for l in zv_ids],device=device),2),width).cpu().numpy()
        assert np.isfinite(zz).all()
        for k,l in enumerate(zv_ids):
            j=sub[l]
            n=image[j]
            idx=len(rows[j])
            v=sample(zz[k],legal[j],float(tapes[j][idx+1]))
            q=advance(states[j],masks,[v,n],WINDOW-idx-1)
            assert q is not None
            result[j]=(v,n,q)
    return result
