"""Store all held-out T01 query scores and density diagnostics under the frozen snapshot."""
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import torch

from p141core import DATA, MAN, SUB, gzip_rows, read, table
from model141 import native_dual, batch, nll


@torch.inference_mode()
def group(case):
    name,ck,rows,freq=case
    torch.set_num_threads(1)
    base=native_dual(ck).eval()
    out=[]
    for y in rows:
        x,t,p,s,*_=batch([y],"cpu")
        c=torch.tensor([y["prop"],y["mid"],y["far"]],dtype=torch.float32)
        length=len(y["seq"].split())
        z=base(x.repeat(3,1),prop=c,sym=s.repeat(3,1))[0]
        v,n=nll(z,t.repeat(3,1))
        M=(-v/n).tolist()
        bins=lambda e,g:(int(np.floor(e/.35)),int(np.floor(g/.50)))
        densities=[freq[bins(*y[k])] for k in ("prop","mid","far")]
        out.append(dict(arm=name,id=y["id"],composition=y["composition"],scope=y["scope"],axis=y["axis"],fold=y["split"],
                score_true=M[0],score_mid=M[1],score_far=M[2],distance_mid=y["distance"][1],distance_far=y["distance"][2],
                empirical_train_density_true=densities[0],empirical_train_density_mid=densities[1],empirical_train_density_far=densities[2],
                true_mid=M[0]-M[1],mid_far=M[1]-M[2],true_far=M[0]-M[2]))
    return out


if __name__=="__main__":
    a=list(gzip_rows(DATA/"dataset_A_snapshot.jsonl.gz"))
    idx={r["id"]:r for r in a}
    b=[idx[r["id"]]|r for r in gzip_rows(DATA/"T01_queries.jsonl.gz") if r["split"] in ("Validation","Calibration")]
    freq=Counter((int(np.floor(r["prop"][0]/.35)),int(np.floor(r["prop"][1]/.50))) for r in a if r["split"]=="Train")
    info=read(MAN/"baseline_checkpoints.json")["dual"][0]
    tasks=[("FrozenDual",info,b,freq)]
    for p in sorted((SUB[142]/"training").glob("*/training_receipt.json")):
        rec=read(p)
        w=rec["validation_selected"]
        tasks.append((rec["arm"],info|{"path":w["checkpoint"],"sha256":w["checkpoint_sha256"]},b,freq))
    with ProcessPoolExecutor(max_workers=5) as ex:
        results=list(ex.map(group,tasks))
    flat=[a for r in results for a in r]
    table(SUB[142]/"Heldout_All_Query_Scores.csv",flat)
    from scipy.stats import spearmanr
    out=[]
    for r in results:
        d=np.array([x["true_far"] for x in r])
        x=np.array([np.log1p(x["empirical_train_density_true"])-np.log1p(x["empirical_train_density_far"]) for x in r])
        out.append(dict(arm=r[0]["arm"],n=len(r),distinct_groups=len({x["composition"] for x in r}),
                correct_NLL=-np.mean([x["score_true"] for x in r]),near_NLL=-np.mean([x["score_mid"] for x in r]),
                far_NLL=-np.mean([x["score_far"] for x in r]),order_rate=np.mean(d>0),frequency_margin_spearman=spearmanr(d,x).statistic))
    table(SUB[142]/"Heldout_Query_Summary.csv",out)
