"""Measure the actual CPU cost of every cap failure in the locked P376 panel."""
import csv
import json
from time import perf_counter

import numpy as np
import torch
from probability_audit import OUT, STAGE, IDS, STOI, Grammar, Masks, Prefix, teacher, gather, probs, branch_states, policy_counts, write_csv, sha, TEACHER
from teacher_cost import DEST, make_policy


def table(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def main():
    torch.set_num_threads(6)
    torch.set_num_interop_threads(1)
    lock=json.loads((OUT/"manifests/execution_lock.json").read_text())
    assert sha(TEACHER)==lock["teacher_sha256"]
    ids={r["id"] for r in table(STAGE/"P376_TopK_Retained_Mass.csv")
         if r["policy"]=="Adaptive32" and r["cap_fail"]=="True"}
    m=teacher()
    g=Grammar(STOI)
    masks=Masks(g)
    details=[]
    exact=np.load(STAGE/"frozen_exact_distributions.npz",allow_pickle=False)["q"]
    with torch.inference_mode():
        for i,row in enumerate(table(STAGE/"P376_Prefix_Manifest.csv")):
            if row["id"] not in ids:
                continue
            row=dict(row,prefix=json.loads(row["prefix"]),energy=float(row["energy"]),remaining=int(row["remaining"]))
            a=json.loads(row["allowed"])
            start=perf_counter()
            s=Prefix(g)
            for t in row["prefix"][1:]:
                s.append(IDS[t])
            branches=branch_states(s,a,row["remaining"],masks)
            z,tc=gather(m,[(row["prefix"],row["energy"],row["system"])],1)
            probs1=probs(z[0],a)
            count,fail=policy_counts(np.sort(probs1[a])[::-1])
            common=perf_counter()-start
            assert fail
            for name,k in (("Adaptive cap only",count[4]),("Exact fallback",count[-1])):
                t0=perf_counter()
                q,r=make_policy(m,row,dict(id=row["id"],phase=row["phase"],support_n=len(a)),branches,probs1,k,48,name)
                tv=float(np.abs(q-exact[i]).sum()/2)
                r.update(first_s=tc[0]["seconds"],complete_wall_s=common+perf_counter()-t0,tv_to_primary_exact=tv)
                if name=="Exact fallback":
                    assert tv<=1e-4
                details.append(r)
    assert len(details)==2*len(ids)
    write_csv(DEST/"P377_cap_failure_cost.csv",details)
    print("actual cap failure cases",len(ids),"comparisons",len(details))
    assert not torch.cuda.is_initialized()


if __name__=="__main__":
    main()
