"""Find the first observed deviation between numerical and solver decisions."""
import gzip
import itertools
import json
from p400_common import OUT,key,read,table
from pathlib import Path

ROOT=OUT/"P402_batch_order_numerical_consistency"
def trace(where):
    paths=sorted(where.glob("trace_*.json.gz"))
    v=[]
    for p in paths:
        with gzip.open(p,"rt") as f:
            v.append(json.load(f))
    return v

def first(xs,ys,transform):
    for i,(x,y) in enumerate(itertools.zip_longest(xs,ys,fillvalue=None)):
        a,b=(transform(v) if v is not None else None for v in (x,y))
        if a!=b:return i,a,b
    return None,None,None

def main():
    rows=[]
    for j in read(OUT/"manifests/development.json"):
        where=OUT/"raw/p402"/key(j["id"])
        reference=trace(where/"native_serial")
        for arm in ("native_numpy","native_unordered","native_reverse","native_shuffle","native_original","native_k4","native_k16"):
            actual=trace(where/arm)
            for i,(a,b) in enumerate(zip(reference,actual)):
                n,x,y=first(a["fg"],b["fg"],lambda r:r)
                tx=first(a["states"],b["states"],lambda r:(r[0],r[1]))
                flags=first(a["states"],b["states"],lambda r:r[0])
                flags_ls=first(a["states"],b["states"],lambda r:(r[0],r[5]))
                accepts=first([u for u in a["states"] if u[0][0]==1],[u for u in b["states"] if u[0][0]==1],
                              lambda r:r[1])
                rows.append(dict(case=j["id"],arm=arm,solver=i,first_fg_difference=n,fg_scalar=x,fg_candidate=y,
                    first_point_or_request_difference=tx[0],point_or_request_scalar=tx[1],point_or_request_candidate=tx[2],
                    first_control_flag_difference=flags[0],task_scalar=flags[1],task_candidate=flags[2],
                    first_integer_workspace_projection_difference=flags_ls[0],workspace_scalar=flags_ls[1],workspace_candidate=flags_ls[2],
                    first_accepted_point_difference=accepts[0],accepted_scalar=accepts[1],accepted_candidate=accepts[2]))
    table(ROOT/"P402_First_Solver_Divergence.csv",rows)
    print(len(rows),"stage2 solver trace comparisons")

if __name__=="__main__":
    main()
