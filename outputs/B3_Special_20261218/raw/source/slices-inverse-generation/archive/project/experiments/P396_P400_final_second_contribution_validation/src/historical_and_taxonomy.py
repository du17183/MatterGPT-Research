from collections import Counter,defaultdict
from pathlib import Path
from p400_common import OUT,EX,P370,csvrows,read,sha,table

P=OUT/"P396_objective_budget_semantics"
C=OUT/"P398_counterexample_recovery_confirmation"

def main():
    h=EX/"P348_P352_structure_aware_differentiation"
    c=EX/"P268_P290_constrained_generation_second_contribution"
    z=EX/"P387_P395_algorithm_combination_discovery"
    t=EX/"P190_P194_node_coverage_constrained_diffusion"
    assets=[
      h/"P352_independent_confirmation/P352_README.md",h/"P352_independent_confirmation/P352_Paired_Effects.csv",
      h/"src/derivatives.py",h/"src/batch_reduce.c",h/"build/batch_reduce.so",
      EX/"P314_P337_p96_reconstruction_optimization/src/algebra.py",
      P370/"P370_README.md",P370/"P370_Paired_Effects.csv",P370/"src/p96_worker.py",
      z/"P395_README.md",z/"P395_Second_Contribution_Ranking.md",
      z/"P388_BC_combination/P388_Maxfun_Contract_Counterexample.md",
      z/"raw/quality_counterexample.json",t/"P190_failure_attribution/P190_Failure_Registry.csv",
      c/"src/native_repair.py",c/"P272_I04_counterexample_backtracking/repair_attempts.csv",
      P370/"src/repair_pilot.py",P370/"P370_Backtracking_Results.csv",
      z/"raw/repair_decisions.json",z/"P389_BD_CD_combinations/P389_CD_Comparison.csv",
    ]
    table(P/"P396_Historical_Source_Lock.csv",[dict(path=str(p),sha256=sha(p)) for p in assets])
    old=[]
    for r in csvrows(P370/"P370_Ordered_FD_Results.csv"):
        if r["panel"]!="independent" or r["arm"] not in ("B1","B6"):continue
        p=P370/r["receipt"]
        v=read(p)
        assert (v["status"],v.get("cif_sha") or "")==(r["status"],r["cif_sha"])
        old.append(dict(case=r["case"],arm=r["arm"],source=str(p),sha256=sha(p),cif_sha=r["cif_sha"],
            status=r["status"],materialized_F=r["materialized_F"],optimizer=r["optimization_identity"]))
    assert len(old)==128
    table(P/"P396_Historical_P370_Receipts.csv",old)
    roster=csvrows(C/"P398_Natural_Failure_Manifest.csv")
    sources={}
    for f in sorted({r["solver_evidence"] for r in roster}):
        p=Path(f)
        if p.is_file():
            obj=read(p)
            sources[f]={u["row_id"]:u["geometry"] for u in obj}
    phase=[]
    for r in roster:
        g=sources.get(r["solver_evidence"],{}).get(r["id"],{})
        v=g.get("reason") or g.get("parse_error") or ""
        reasons=r["status"]
        phase.append(dict(id=r["id"],scope=r["scope"],taxonomy=r["taxonomy"],archive_status=reasons,actual_reason=v,
        underlying_cif=g.get("cif"),raw_geometry_receipt=g.get("source_path"),joined=bool(g),
        editable=r["actionable"],feasible_domain="native EOS failure and original proof" if r["actionable"]=="True"
            else "not established for this category"))
    table(C/"P398_Failure_Taxonomy.csv",phase)
    print("historical checks",len(assets),len(old),"natural failures",len(phase),"raw reason join",sum(x["joined"] for x in phase))

if __name__=="__main__":main()
