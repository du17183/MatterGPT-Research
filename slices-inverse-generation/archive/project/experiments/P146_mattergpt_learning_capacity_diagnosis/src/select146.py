"""Select the broad MLE checkpoint using only the locked small validation panel."""
from p146 import *
from infer146 import c_candidates

def main():
    curves=list(csv_rows(DATA/"training/C_MLE/validation.csv"))
    eid=read(MAN/"inference_identity.json")
    pool={r["arm"]:r for r in csv_rows(DATA/"validation/all_arm_summary.csv") if r["selection"]=="RAW"}
    select={r["arm"]:r for r in csv_rows(DATA/"validation/all_arm_summary.csv") if r["selection"]=="D4"}
    base=pool["T0__C2__center"];bu=select["T0__C2__center"]
    stats=[]
    for name,ck in eid["candidate_mle"].items():
        k=ck["step"]
        t={r["condition"]:float(r["token_nll"]) for r in curves if int(r["step"])==k}
        tag=name+"__C2__center"
        raw,level=pool[tag], select[tag]
        rd=float(raw["valid"])-float(base["valid"]);ud=float(level["unique_ratio"])-float(bu["unique_ratio"])
        ok=min(rd,ud)>=-.05 and t["correct"]<t["ablate_both"]
        stats.append(dict(model=name,step=k,validation_nll=t["correct"],validation_nll_mean=t["ablate_both"],
           raw_reasonable=raw["valid"],raw_reasonable_change=rd,d4_unique=level["unique_ratio"],d4_unique_change=ud,pass_guards=ok,
           D4_joint=level["joint"],D4_geometry=level["geometry"],raw_joint=raw["joint"],D4_eform=level["eform_hit"],
           D4_gap=level["gap_hit"],D4_energy_MAE=level["eform_error_MAE"] if "eform_error_MAE" in level else "",
           D4_gap_MAE=level["gap_error_MAE"] if "gap_error_MAE" in level else "",
           sha256=ck["sha256"]))
    stats.sort(key=lambda r:(r["validation_nll"],r["step"]))
    chosen=next((r for r in stats if r["pass_guards"]),stats[0])
    table(SEC["C"]/"P146C_MLE_Checkpoint_Comparison.csv",stats)
    save(MAN/"selection_before_discovery.json",dict(selected=chosen["model"],checkpoint_sha256=chosen["sha256"],
         passed=chosen["pass_guards"],proof_source_sha=sha(DATA/"validation/all_arm_summary.csv"),all_rows=stats))
    print("pre-discovery selection",chosen,flush=True)

if __name__=="__main__":main()
