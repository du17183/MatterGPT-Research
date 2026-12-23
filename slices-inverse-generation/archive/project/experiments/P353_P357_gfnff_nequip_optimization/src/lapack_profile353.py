"""Compare same native topology under a function-boundary LAPACK observer."""
import ctypes
import os
from time import perf_counter_ns
from common353 import A,B,captured,csvout
from slices.gfnff_helper import run_gfnff_helper
import numpy as np

def main():
    class Timings(ctypes.Structure):
        _fields_=[("calls",ctypes.c_uint64),("ns",ctypes.c_uint64),("max_n",ctypes.c_uint64)]
    read=ctypes.CDLL(None).p353_read_slot
    read.restype=Timings
    read.argtypes=[ctypes.c_int]
    os.chdir(A)
    source=sorted(captured("nbf"),key=lambda p:int(p[1]["nbf"].splitlines()[0]))
    rows=[]
    for j in (0,len(source)//4,len(source)//2,3*len(source)//4,-1):
        c,t=source[j]
        for k in range(3):read(k)
        clock=perf_counter_ns()
        out=run_gfnff_helper(t["nbf"])
        elapsed=perf_counter_ns()-clock
        # The core normalizes occasional NaNs in vbond after the callback.
        consistent=all(np.array_equal(np.asarray(t["gfnff"][k]),np.asarray(out[k]),equal_nan=True)
                       for k in ("blist","alist","vangl","vbond"))
        events=[read(k) for k in range(3)]
        rows.append(dict(case_id=c["case_id"],n=c["n"],native_init_and_export_ns=elapsed,topology_same=consistent,
            **{f"{key}_{field}":getattr(record,field) for key,record in zip(("dsyev","dsytrf","ssytrf"),events,strict=True)
               for field in ("calls","ns","max_n")}))
        csvout(A/"native_lapack_profile.csv",rows)
        print(rows[-1],flush=True)
if __name__=="__main__":main()
