"""Assess selected-entry Gram evaluation without a full m×m allocation."""
import hashlib
import csv
from pathlib import Path
from time import perf_counter_ns
import numpy as np

from study import panel

R=Path(__file__).resolve().parents[1]

def main():
    out=[]
    for row,data,ctx in panel():
        lo,hi=np.asarray(data["opts"]["bounds"]).T
        for phase,x in (("initial",np.clip(data["x0"],lo,hi)),("solution",np.asarray(data["output"]["x"]))):
            g,A=ctx.inputs(x)
            X=A@g
            baseline=(X@A.T)[ctx.i,ctx.j]
            ref_estimated_bytes=8*len(A)*len(A)
            i, j=ctx.i,ctx.j
            for rep in range(9):
                methods=("dense","gathered_einsum","gathered_batched_matmul")
                for arm in methods[rep%3:]+methods[:rep%3]:
                    start=perf_counter_ns()
                    if arm=="dense":
                        v=(X@A.T)[i,j]
                        size=ref_estimated_bytes
                    elif arm=="gathered_einsum":
                        v=np.einsum("ij,ij->i",X[i],A[j],optimize=False)
                        size=8*7*len(i)
                    else:
                        v=(X[i,None,:]@A[j,:,None]).reshape(-1)
                        size=8*7*len(i)
                    out.append(dict(case=row["case_id"],phase=phase,rep=rep,method=arm,wall_ns=perf_counter_ns()-start,
                                    edges=len(A),requested=len(i),estimated_aux_bytes=size,
                                    same_fp64=(v.tobytes()==baseline.tobytes()),max_abs=float(np.abs(v-baseline).max(initial=0.))))
    with (R/"evidence/top5_numeric_probe.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)
if __name__=="__main__":main()
