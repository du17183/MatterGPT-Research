"""Measure accepted branch-row errors and compare rejection frequencies."""
from collections import Counter
from pathlib import Path
import csv
import json
import pickle
import sys

import numpy as np
from slices.core import SLICES
from deep_solver import DeepProblem,optimize

lab=Path(sys.argv[1])
parser=SLICES(relax_model="none")
accepted_rows=[]
details=[]
temp={}
for f in (lab/"development/replay").glob("*.json"):
    old=json.loads(f.read_text())
    if old["split"]!="D_dev":
        continue
    for r in old["trace"]["p8"]:
        yes=bool(r["branch_count"])
        temp.setdefault("cross" if yes else "stay",[]).append(bool(r["accepted"]))
    path=next(x for x in (lab/"development/capture").glob("*/state_0.pickle")
              if old["state_sha"]==__import__("hashlib").sha256(x.read_bytes()).hexdigest())
    packet=pickle.loads(path.read_bytes())
    a=packet["args"]
    old_problem=DeepProblem(parser.func,a)
    probe=DeepProblem(parser.func,a)
    def record(d):
        if not len(d.toggled):
            return
        matrix=probe.exact(d.xnew,d.candidate,rows=d.toggled)
        old_approx=d.state.jac[d.toggled]
        norm=max(1e-12,np.linalg.norm(matrix))
        prior_rel=np.linalg.norm(old_approx-matrix)/norm
        ss=d.step@d.step
        if ss<=1e-24:
            update=old_approx
        else:
            update=old_approx+np.outer(d.error[d.toggled],d.step)/ss
        posterior_rel=np.linalg.norm(update-matrix)/norm
        rel_scale=max(1e-12,np.linalg.norm(probe.exact(d.xnew,d.candidate)))
        left=d.state.frame.signature[d.toggled]
        right=d.candidate.signature[d.toggled]
        outside=probe.nfit+probe.ncovered
        for j,u,v in zip(d.toggled,left,right):
            kind="COVERED_CLAMP" if j<outside else ("PAIR_CUTOFF" if (int(u)>>1)!=(int(v)>>1) else "PAIR_CLAMP")
            offset=j-outside
            oldmargin=newmargin=None
            if j>=outside:
                rc=probe.pair_lj[offset,0]
                oldmargin=float(d.state.frame.pair_dist[offset]-rc)
                newmargin=float(d.candidate.pair_dist[offset]-rc)
            accepted_rows.append(dict(case=old["case"],iteration=d.iteration,residual_row=int(j),kind=kind,
                           original_branch=int(u),new_branch=int(v),old_cutoff_margin=oldmargin,new_cutoff_margin=newmargin))
        details.append(dict(case=old["case"],iteration=d.iteration,rows=len(d.toggled),active_before=int(d.state.frame.pair_active.sum()),
         active_after=int(d.candidate.pair_active.sum()),rho=float(d.rho),before_relative_to_rows=float(prior_rel),
         after_relative_to_rows=float(posterior_rel),before_relative_to_full=float(np.linalg.norm(old_approx-matrix)/rel_scale),
         after_relative_to_full=float(np.linalg.norm(update-matrix)/rel_scale),
         old_gradient_error_norm=float(np.linalg.norm(old_approx-matrix)),secant_gradient_error_norm=float(np.linalg.norm(update-matrix))))
    optimize(old_problem,packet["x0"],packet["lo"],packet["hi"],"p8",record=record)
for filename,rows in (("Accepted_Branch_Row_Transitions.csv",accepted_rows),("Branch_Row_Jacobian_Error.csv",details)):
    with (lab/"development"/filename).open("w") as fp:
        w=csv.DictWriter(fp,list(rows[0]))
        w.writeheader()
        w.writerows(rows)
info={k:dict(tries=len(r),rejects=r.count(False),rejections=r.count(False)/len(r)) for k,r in temp.items()}
info.update(row_kind=dict(Counter(r["kind"] for r in accepted_rows)),accepted_cross_decisions=len(details),
            median_prior_relative_full=float(np.median([r["before_relative_to_full"] for r in details])),
            median_secant_relative_full=float(np.median([r["after_relative_to_full"] for r in details])))
(lab/"development/Branch_Attribution_Diagnostics.json").write_text(json.dumps(info,indent=2)+"\n")
print(json.dumps(info),flush=True)
