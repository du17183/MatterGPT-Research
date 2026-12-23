"""Gate P397 on the repeated witness and identical real gradient/solver paths."""
from p400_common import OUT, key, read, put, table

P=OUT/"P396_objective_budget_semantics"


def identity(r):
    return (r["status"],r.get("cif_sha"),r["native_forces"],
            r["result"]["graph_cert_sha256"],
            [tuple(a[k] for k in ("x0_sha","target_sha","bounds_sha","x_end_sha","gradient_sha","f_end","nit",
                                 "physical_scalar_evaluations","task","trace_sha"))
             for a in r["optimizer"]])


def main():
    j,=read(OUT/"manifests/limit_jobs.json")
    d=OUT/"raw/p396"/key(j["id"])
    v={p.name:read(p/"receipt.json") for p in sorted(d.iterdir())}
    assert len(v)==8,len(v)
    old=OUT.parent/"P387_P395_algorithm_combination_discovery"/"raw/quality_counterexample.json"
    expected,=read(old)
    legacy=(v["legacy_native"]["cif_sha"]==expected["A_sha"] and v["legacy_ordered"]["cif_sha"]==expected["B_sha"])
    full=all(v[k]["status"]=="UNIQUE_CIF" and v[k]["optimizer"] for k in v)
    verdict={}
    for pair in (("native_serial","legacy_native"),("native_serial","native_ordered"),
                 ("hard_serial","hard_ordered"),("cap_serial","cap_ordered")):
        a,b=pair
        verdict[a+" vs "+b]=bool(full and identity(v[a])==identity(v[b]))
    for k in ("hard_serial","hard_ordered","cap_serial","cap_ordered"):
        x=v[k]["optimizer"][0] if full else {}
        verdict[k+" cap_valid"]=bool(x and x["physical_scalar_evaluations"]<=x["physical_budget"] and
                                           x["rejected_complete_fg"]==1)
    verdict["legacy witness reproduced"]=legacy
    flatten=[]
    for arm,r in v.items():
        for data in r["optimizer"] or [{}]:
            flatten.append(dict(arm=arm,status=r["status"],cif=r.get("cif"),cif_sha=r.get("cif_sha"),
                                wall_s=r["wall_s"],result_force=(r.get("native_forces") or {}).get("last_force_norm"),
                                **{k:w for k,w in data.items() if k!="gradient_events"}))
    table(P/"P396_Function_Evaluation_Accounting.csv",flatten)
    table(P/"P396_D01_B_Physical_Evaluation_Comparison.csv",flatten)
    for k,rows in (("Equal_Semantics",[r for r in flatten if r["arm"].startswith("native")]),
                   ("Equal_Budget",[r for r in flatten if r["arm"].startswith(("hard","cap"))]),
                   ("Solver_Termination_Comparison",flatten)):
        table(P/f"P396_{k}_Results.csv" if not k.endswith("Comparison") else P/f"P396_{k}.csv",rows)
    if not (P/"gate.json").exists():
        put(P/"gate.json",dict(pass_=all(verdict.values()),details=verdict))
    print("P396",verdict,flush=True)
    return all(verdict.values())


if __name__=="__main__":
    main()
