"""Reward sensitivity and risk audit on the already frozen historical candidates."""
from collections import defaultdict
import ast

import numpy as np
from sklearn.metrics import average_precision_score
from scipy.stats import spearmanr

from shared import DATA, arm, csv_read, csv_write, load_gzip
from credit import ALL, CHOICES, OK


def main():
    rs = [r for r in load_gzip(DATA/"authenticated_pools.jsonl.gz") if r["cohort"]=="P116/test" and r["decode"]=="C2"]
    known = {r["pool_id"]: r for r in csv_read(arm(410)/"pool_counterfactual_credits.csv") if r["fold"]=="discovery"}
    flags = defaultdict(list)
    sensitivity = []
    for q in rs:
        t = known[q["pool_id"]]
        loo = np.asarray(ast.literal_eval(t["leave_one_out"]))
        target = np.asarray(ast.literal_eval(t["independent_oracle_marginal"])) > 1e-8
        quality = np.asarray(ast.literal_eval(t["independent_quality"]))
        rows = q["rows"]
        counts = {r["e3"]: sum(x["valid"] and x["e3"]==r["e3"] for x in rows) for r in rows if r["valid"]}
        for j,r in enumerate(rows):
            tags = ["all"]
            tags.append("invalid" if not r["valid"] else "valid")
            if r["valid"] and r["e3"] is not None:
                tags.append("E3_repeat" if counts[r["e3"]]>1 else "E3_singleton")
            if r["valid"] and r["joint"]:
                tags.append("independent_joint_hit")
            if r["valid"] and not r["joint"]:
                tags.append("independent_joint_miss")
            for k in tags:
                flags[k].append((loo[j], quality[j], target[j]))
        valid = {j for j,r in enumerate(rows) if r["valid"] and r["fingerprint"] and r["P0_error"] is not None and r["P0_error"]<=.35}
        for lam in (.275,.55,.825):
            u = []
            for combo in ALL:
                ok = set(combo)<=valid
                d=sum(q["distance"][i][j] for x,i in enumerate(combo) for j in combo[x+1:])/3
                u.append((quality[list(combo)].sum()/3+lam*d+.12*len(combo)/3) if ok else 0.)
            z = np.where(OK,u,0.).max(axis=1)
            m = z[-1]-z[[255^(1<<j) for j in range(8)]]
            for k in range(8):
                sensitivity.append(dict(pool=q["pool_id"],target=q["target_id"],coefficient=lam,draw=k,value=m[k],
                                        primary=loo[k],truth=int(target[k])))
    csv_write(arm(410)/"reward_strata.csv", [dict(group=k,n=len(v),loo_mean=np.mean(np.asarray(v)[:,0]),
        loo_sd=np.std(np.asarray(v)[:,0],ddof=1),nonzero=np.mean(np.asarray(v)[:,0]>1e-8),
        independent_quality_mean=np.mean(np.asarray(v)[:,1]),truth_positive=np.mean(np.asarray(v)[:,2])) for k,v in flags.items()])
    csv_write(arm(410)/"reward_weight_sensitivity.csv", [
        dict(coefficient=lam,n=len(sub),nonzero=np.mean([r["value"]>1e-8 for r in sub]),
            spearman_vs_primary=spearmanr([r["value"] for r in sub],[r["primary"] for r in sub]).statistic,
            average_precision=average_precision_score([r["truth"] for r in sub],[r["value"] for r in sub]))
        for lam in (.275,.55,.825) for sub in [[r for r in sensitivity if r["coefficient"]==lam]]])


if __name__=="__main__":
    main()
