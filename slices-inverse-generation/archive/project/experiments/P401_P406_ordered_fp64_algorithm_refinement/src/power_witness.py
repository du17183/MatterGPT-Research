"""Isolate scalar vs elementwise power on the original d_fast_01 witness."""
from itertools import islice
from pathlib import Path
import numpy as np
from kernel import Kernel
from micro402 import compare
from objective_budget import points,steps
from p400_common import OUT,table
from study import panel

_,record,ctx=next(islice(panel(),1,None))
q=Kernel(ctx)
lo,hi=np.asarray(ctx.opt["bounds"]).T
x=np.clip(record["x0"],lo,hi)
p=points(x,steps(x,lo,hi,1e-8),np.arange(len(x)))
_,_,_,g,r=q.data(p)
rows=[]
terms=[
    ("Gram residual",g-ctx.targ,2,np.ones_like(g,dtype=bool)),
    ("covered bond ratio",ctx.bsig/np.sqrt(np.maximum(g[:,ctx.diag],1e-10)),12,np.ones_like(g[:,ctx.diag],dtype=bool)),
    ("active uncovered ratio",ctx.sig/np.maximum(r,1e-8),12,np.maximum(r,1e-8)<ctx.cut),
]
for name,bases,k,mask in terms:
    values=np.asarray(bases[mask],dtype=np.float64)
    scalar=np.asarray([v**k for v in values])
    array=values**k
    desc=compare(scalar,array)
    idx=int(np.argmax(np.abs(scalar-array))) if len(values) else None
    rows.append(dict(case="d_fast_01",step=name+" applying same input with different exponent path",
        count=len(values),degree=k,common_base=values[idx].hex() if idx is not None else None,
        scalar_result=scalar[idx].hex() if idx is not None else None,numpy_result=array[idx].hex() if idx is not None else None,**desc))
table(OUT/"P401_source_mechanism_audit/P401_Power_Operation_Witness.csv",rows)
print(rows)
