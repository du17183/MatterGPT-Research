"""Read-only summary and separate invariance transformations on fixed P247 data."""
from collections import Counter
import csv
import sys

import numpy as np
from scipy.stats import spearmanr, mannwhitneyu
from prefix_audit import A,D,COUNTS,LABEL_NAMES,graph,arr_edges,read_rows,load,key,switch,neg,write_csv,dump

def csv_rows(f):
    with f.open() as fi:
        return list(csv.DictReader(fi))

def finite(r):
    return float(r) if np.isfinite(r) else None

def summarize():
    rows=csv_rows(A/"structure_invariants.csv")
    full=[]
    for tier in ("Train","Validation"):
        block=[r for r in rows if r["split"]==tier]
        for label in LABEL_NAMES:
            values=np.array([int(r[label]) for r in block])
            groups={k:np.array([float(r[k]) for r in block]) for k in ("nodes","source_length","e","gap")}
            full.append(dict(split=tier,label=label,n=len(values),missing=0, mean=float(values.mean()),
              min=int(values.min()),p25=float(np.quantile(values,.25)),median=float(np.median(values)),
              p75=float(np.quantile(values,.75)),max=int(values.max()),mode=int(Counter(values).most_common(1)[0][0]),
              mode_count=Counter(values).most_common(1)[0][1],
              rho_nodes=finite(spearmanr(values,groups["nodes"]).statistic),rho_length=finite(spearmanr(values,groups["source_length"]).statistic),
              rho_e=finite(spearmanr(values,groups["e"]).statistic),rho_gap=finite(spearmanr(values,groups["gap"]).statistic)))
    write_csv(A/"P247_Invariant_Distributions.csv",full)
    data=csv_rows(A/"historical_generated_graph_quality.csv")
    old=[]
    for arm in sorted({r["arm"] for r in data}):
        a=[r for r in data if r["arm"]==arm]
        for label in COUNTS:
            z=[[int(r[label]) for r in a if r[label] and (r["cif_reasonable_geometry"]=="True")==success]
               for success in (True,False)]
            u=mannwhitneyu(*z).statistic if z[0] and z[1] else None
            old.append(dict(arm=arm,label=label,requests=len(a),parser_missing=len(a)-sum(map(len,z)),
               geometry_pass_parseable=len(z[0]),geometry_fail_parseable=len(z[1]),
               reasonable_median=float(np.median(z[0])) if z[0] else None,
               failed_median=float(np.median(z[1])) if z[1] else None,
               auc_descriptive=float(u/(len(z[0])*len(z[1]))) if u is not None else None))
    write_csv(A/"P247_Historical_Graph_Associations.csv",old)
    r=list(read_rows())
    checks=[]
    for i in load(D/"probe_panel_indices.json")["train"][:96]:
        a=r[i]
        n=len(a["atoms"])
        edges=arr_edges(a["raw_edges"])
        vv=graph(n,edges,True)
        rng=np.random.default_rng(int(key("P247 separate transforms",a["id"])[:15],16))
        pp=rng.permutation(n)
        phi=rng.integers(-2,3,size=(n,3)).tolist()
        U=np.array([[1,1,0],[0,1,1],[0,0,1]],int)
        tests={"node_permutation":tuple((int(pp[u]),int(pp[v]),t) for u,v,t in edges),
            "edge_order":tuple(edges[j] for j in rng.permutation(len(edges))),
            "edge_direction":tuple((v,u,neg(t)) for u,v,t in edges),
            "switching":switch(edges,phi),
            "unimodular":tuple((u,v,tuple(np.array(t)@U)) for u,v,t in edges)}
        for name,v in tests.items():
            assert graph(n,v,True)==vv
            checks.append(dict(structure=a["id"],transform=name,pass_invariants=True))
    write_csv(A/"P247_Separate_Invariance_Transforms.csv",checks)
    # The two ± direction records count one periodic edge. Zero loops are excluded.
    one=graph(1,[(0,0,(2,0,0)),(0,0,(-2,0,0)),(0,0,(0,0,0))],True)
    separate=graph(2,[(0,0,(2,0,0)),(1,1,(0,1,0)),(1,1,(0,0,1))],True)
    assert one[0]==[1,0,1,1,1] and separate[0]==[3,1,3,2,2]
    dump(A/"p247_graph_auxiliary_contracts.json",dict(real_transforms=len(checks),one_node_signed_double=one,
        finite_disconnected=separate,equal_raw_hist_not_expected=True))
if __name__=="__main__":
    summarize()
