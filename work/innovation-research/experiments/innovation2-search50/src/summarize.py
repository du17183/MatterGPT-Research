"""Summarize paired runs at the composition level and preserve terminal denominators."""
import csv
from collections import Counter, defaultdict
import json
from pathlib import Path
import statistics
import sys

import numpy as np


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def interval(values):
    z=np.asarray(values)
    prng=np.random.default_rng(7984021)
    res=np.median(z[prng.integers(0,len(z),size=(10000,len(z)))],axis=1)
    return [float(x) for x in np.quantile(res,[.025,.975])]


def duration(p,r,cmp):
    by_pool=defaultdict(list)
    medians=defaultdict(dict)
    perpool=defaultdict(list)
    for row in r:
        by_pool[row["pool"]].append(row)
    cases=[]
    for group,rows in by_pool.items():
        left={x["repeat"]:x for x in rows if x["mode"]==cmp[0]}
        right={x["repeat"]:x for x in rows if x["mode"]==cmp[1]}
        if not left or not right:
            continue
        assert left.keys()==right.keys()
        for k,b in left.items():
            a=right[k]
            assert a["requests"]==b["requests"]
            perpool[group].append(dict(wall_s=float(b["wall_s"])/float(a["wall_s"]),
              compute=float(b["decode_and_prefill_s"])/float(a["decode_and_prefill_s"]),
              saved=1-float(a["peak_allocated_kv_bytes"])/float(b["peak_allocated_kv_bytes"])))
            cases.append((a,b))
        for metric in perpool[group][0]:
            medians[metric][group]=statistics.median(v[metric] for v in perpool[group])
    if not cases:
        return None
    vals=list(medians["wall_s"].values())
    mode_a,mode_b=cmp
    return dict(run=p,baseline=mode_a,arm=mode_b,compositions=len(vals),individually_faster=sum(x>1 for x in vals),
      pairs=sum(int(a["requests"]) for a,_ in cases),pair_match=sum(int(a["paired_equal"]) for a,_ in cases),
      native=sum(int(a["native"]) for a,_ in cases),median_wall_speedup=statistics.median(vals),bootstrap_95=interval(vals),
      median_compute_speedup=statistics.median(medians["compute"].values()),
      median_saved_KV=statistics.median(medians["saved"].values()),
      min_max_saved_KV=[min(medians["saved"].values()),max(medians["saved"].values())],
      by_pool_median=medians["wall_s"],baseline_batches=Counter(b["batches"] for _,b in cases),
      measured_batches=Counter(a["batches"] for a,_ in cases),
      fallback_groups=sum(int(a.get("fallbacks",0)) for a,_ in cases),
      baseline_fallback_groups=sum(int(b.get("fallbacks",0)) for _,b in cases))


def budget_metrics(raw):
    outputs=[]
    for p in (raw/"007-reserve-memory-inference",raw/"007-reserve-elastic-inference",raw/"007-reserve-natural-inference"):
        if not (p/"scope.json").exists():
            continue
        data=read(p/"metrics.csv")
        for cap in sorted({row["budget_mib"] for row in data}):
            r=[row for row in data if row["budget_mib"]==cap]
            for cmp in (("dense","compact_prefix"),("branch","compact_prefix"),
                        ("elastic_branch","elastic_compact_prefix"),("elastic_branch","compact_prefix")):
                z=duration(p.name,r,cmp)
                if z:
                    outputs.append(dict(budget_mib=int(cap),**z))
    return outputs


def p96(raw):
    groups=defaultdict(dict)
    details=[]
    for p in sorted((raw/"007-p96-audit").glob("*/run-*/receipt.json")):
        x=json.loads(p.read_bytes())
        mode="dense" if p.parents[1].name.startswith("dense") else "compact"
        groups[x["case"]][mode]=x
    for case, arms in sorted(groups.items()):
        a=arms.get("dense")
        b=arms.get("compact")
        if not a or not b:
            raise ValueError(f'Missing arm in {case}')
        ar,br=a["result"],b["result"]
        byte_m=ar['cif_sha256'] is not None and ar['cif_sha256']==br['cif_sha256']
        comp_eq=a['input_composition']==b['input_composition']
        item=dict(case=case,matched_input_and_composition=a['input_sha256']==b['input_sha256'] and comp_eq,
            dense_status=ar['status'],compact_status=br['status'],paired_terminal=ar['status']==br['status'],
            cif_sha_match=byte_m,dense_geometry_result=a['parsed'],compact_geometry_result=b['parsed'])
        details.append(item)
    return details


def reduce_other(raw):
    n=read(raw/"009-011-numerics-v2/precision_certificates.csv")
    scope=json.loads((raw/"021-037-050-reference/scope.json").read_bytes())
    c=read(raw/"009-011-numerics-v2/common_random.csv")
    sc=read(raw/"014-017-probes/015_forced.csv")
    digits=read(raw/"021-026-038-049-phase-proxy/021_external_fixed_reference_hull.csv")
    bv=read(raw/"021-037-050-reference/029_bond_valence.csv")
    student=[]
    for path in sorted(raw.glob("012-013-reserve-*/student_metrics.csv")):
        for s in read(path):
            student.append(dict(seed=path.parent.name.split('-')[-1],**s))
    return dict(numerics={p:dict(unique_prefix_decisions=len(t),direct_agree=sum(x["direct_same"]=="True" for x in t))
            for p in ('FP16','BF16') for t in [[x for x in n if x['precision']==p and float(x['radius'])==.01]]},
        observed_containing_bounds=sum(x['actual_within_bound']=='True' for x in n),
        certified_inside_bounds=sum(x['actual_within_bound']=='True' and x['certified']=='True' for x in n),
        common_mean_var=statistics.mean(float(x['common_variance']) for x in c),
        indep_mean_var=statistics.mean(float(x['independent_variance']) for x in c),
        forced_decisions=sum(int(x['forced']) for x in sc),all_decisions=sum(int(x['decisions']) for x in sc),
        sha_local_reference=scope['reference_sha256'],prior_endpoint_stages=scope['stages'],local_transitions=scope['transitions'],
        actual_hulls=sum(bool(x['reference_hull_formation_eV_atom']) for x in digits),target_hulls=len(digits),
        dft_agreement_max=max(float(x['known_hull_gap_max_abs_discrepancy']) for x in digits),
        bond_valence_assigned=sum(x['assigned']=='True' for x in bv),bond_valence_total=len(bv),student=student)


def main():
    root=Path(sys.argv[1]).resolve()
    raw=root/'raw'
    rep=root/'reports'
    rep.mkdir(exist_ok=True)
    results=dict(gpu_budget=budget_metrics(raw),p96=p96(raw),details=reduce_other(raw))
    (rep/"aggregate_evidence.json").write_text(json.dumps(results,indent=2,ensure_ascii=False)+"\n")
    for name in ('gpu_budget','p96'):
        data=results[name]
        with (rep/(name+"_summary.csv")).open("w") as f:
            w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator="\n")
            w.writeheader()
            w.writerows({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(dict,list)) else v for k,v in r.items()} for r in data)
    for x in results["gpu_budget"]:
        print(x['run'],x['budget_mib'],x['baseline'],x['arm'],x['pairs'],x['pair_match'],
              round(x['median_wall_speedup'],3),[round(v,3) for v in x['bootstrap_95']],
              round(x['median_saved_KV'],3),x['measured_batches'])
    print("P96",len(results['p96']),Counter((x['dense_status'],x['compact_status']) for x in results['p96']),
          sum(x['cif_sha_match'] for x in results['p96']))


if __name__=="__main__":
    main()
