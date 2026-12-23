"""Structure-level comparisons on the two complete development campaigns."""
from collections import defaultdict
import csv
import json
from pathlib import Path
from common353 import D,E,ROOT,csvout,hashfile,paired,read,put

def subset(q,field):
    return [r for r in q if r.get(field+"_ref") is not None and r.get(field+"_alt") is not None and
            (field not in ("gfn_s","stage2_s","relax_s") or (r.get(field+"_ref")>0 and r.get(field+"_alt")>0))]

def main():
    from report338 import compatibility
    checks=[]; effects=[]; timing=[]
    for label,man,folder,comm in (
        ("strong_baseline","p356_strong_roster.json","strong_p96",(("B1","B0"),("B2","B0"),("B6","B0"),("B6","B1"),("B6","B2"))),
        ("Q06","p356_q06_full_roster.json","q06_full_p96",(("B6_GF2","B6"),)),
    ):
        roster=read(ROOT/"manifests"/man)["roster"]
        data={}
        for x in roster:
            group={}
            base=D/folder/"replays"/x["case_id"]
            for p in sorted(base.glob("*/receipt.json")):
                rr=read(p)
                if rr.get("cif"):assert hashfile(Path(rr["cif"]))==rr["cif_sha"]
                solution=(rr.get("optimizer") or [{}])[-1]
                diag=(rr.get("result") or {}).get("diagnostics") or {}
                phase=diag.get("phase_seconds") or {}
                row=dict(campaign=label,case_id=x["case_id"],stratum=x["stratum"],arm=p.parent.name,wall_s=rr["wall_s"],cpu_s=rr.get("cpu_s"),
                     gfn_s=rr.get("gfn_wall_s",phase.get("get_inner_p_target")),raw_GFN_cpu_s=rr.get("gfn_cpu_s"),
                     stage2_s=solution.get("stage2_wall_s"),relax_s=sum(phase.get(k,0.) for k in ("relax","relax_large_cell1","relax_large_cell2")),
                     f_native_or_materialized=solution.get("materialized_f_values"),convergence_task=solution.get("task"),
                     force_calls=rr.get("force_calls"),peak_kib=rr.get("peak_kib"),status=rr["status"],code=solution.get("warnflag"),
                     cif_sha=rr.get("cif_sha"),cif=rr.get("cif"),gf_threads=rr.get("vendor_threads"))
                timing.append(row)
                group[p.parent.name]=(rr,row)
            data[x["case_id"]]=group
        for a,b in comm:
            q=[]
            for x in roster:
                key=x["case_id"]
                m,dt=data[key][a];n,ct=data[key][b]
                z=compatibility(m,n)
                if a=="B6_GF2" and dt["status"]!=ct["status"]:raise RuntimeError("Safety stop: Q06 changed status")
                sensor=dict(case_id=key,stratum=x["stratum"],id=label,candidate=a,reference=b,scope="full_P96",**z)
                sensor.update(force_calls_match=dt["force_calls"]==ct["force_calls"],F_calls_match=dt["f_native_or_materialized"]==ct["f_native_or_materialized"])
                checks.append(sensor)
                fields=("wall_s","cpu_s","gfn_s","raw_GFN_cpu_s","stage2_s","relax_s","peak_kib")
                q.append({"case_id":key,"stratum":x["stratum"]} |
                     {k+"_ref":ct[k] for k in fields} | {k+"_alt":dt[k] for k in fields})
            for f in fields:
                use=subset(q,f)
                if not use:continue
                z=paired(use,f+"_ref",f+"_alt")
                import numpy as np
                x0=[v[f+"_ref"] for v in use]; x1=[v[f+"_alt"] for v in use]
                value_unit="KiB" if f=="peak_kib" else "s"
                effects.append(dict(id=label,candidate=a,reference=b,outcome=f,scheduled=len(q),unit=value_unit,
                                 reference_p50=np.quantile(x0,.5),candidate_p50=np.quantile(x1,.5),
                                 reference_p95=np.quantile(x0,.95),candidate_p95=np.quantile(x1,.95),**z))
    csvout(D/"full_p96_runtime.csv",timing)
    csvout(D/"full_p96_quality.csv",checks)
    csvout(D/"full_p96_effects.csv",effects)
    equal=read(D/"q06_equal_cores.json")
    compare=[]
    for pair in sorted(set(x["trial"] for x in equal)):
        data={x["mode"]:x for x in equal if x["trial"]==pair}
        q=data["1x2"];r=data["2x1"]
        ro={x["case_id"]:x["signature"] for x in r["jobs"]}
        qo={x["case_id"]:x["signature"] for x in q["jobs"]}
        assert len(ro)==2 and qo==ro
        compare.append(dict(trial=pair,stratum="batch",alt=q["wall_s"],ref=r["wall_s"],candidate_cpu=q["total_cpu_s"],
            baseline_cpu=r["total_cpu_s"],topology_bitwise=True))
    csvout(D/"q06_equal_cores_comparison.csv",compare)
    values=paired(compare,"ref","alt")
    values["note"]="bootstrap unit is two independent requests together at fixed CPU core budget"
    put(D/"q06_equal_cores_effect.json",json.dumps(values,indent=2))
    print("Full comparison",len(timing),len(checks),len(effects))
if __name__=="__main__":main()
