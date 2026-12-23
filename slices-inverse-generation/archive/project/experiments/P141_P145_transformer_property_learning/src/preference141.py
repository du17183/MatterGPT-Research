"""Admit only original, identifiable historical pools for the proxy-led preference test."""
from p141core import DATA, P, MAN, read, csv_rows, table, vocab, composition, save, sha
from data141 import preferences, coverage
from constraints import Grammar

if __name__=="__main__":
    vp=vocab()
    g=Grammar(vp)
    historical=[r for s in ("pilot","test") for r in read(P[116]/f"manifests/{s}_targets.json")]
    final_lock=read(MAN/"holdout_lock.json")
    # Exact composition eligibility for Final cohort B is already independent
    # from the entire historical P116 corpus and target ledger.
    h={composition(r["composition"]) for r in historical}
    rows,counts,skipped=preferences(vp,g,h,"_v2")
    v=coverage(rows,"fold")
    data=dict(counts=v,pair_categories=counts,skipped=skipped,
              preference_scientific_pass=v.get("Train",{}).get("groups",0)>=30
               and sum(v.get(k,{}).get("groups",0) for k in ("Validation","Calibration"))>=12,
              holdout_lock_sha=sha(MAN/"holdout_lock.json"),prop_training_predictor="ALIGNN",eform_corroboration="P0",
              independent_gap_evaluator="UNAVAILABLE",soft_confidence="NOT_RUN")
    table(DATA/"C_split_v2.csv",({k:v for k,v in r.items() if not k.endswith("_text")} for r in rows))
    save(DATA/"C_receipt_v2.json",data)
    print(data,flush=True)
