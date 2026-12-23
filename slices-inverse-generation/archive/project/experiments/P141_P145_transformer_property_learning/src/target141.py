"""Freeze diagnostic/discovery targets and independently reserved historical-source references."""
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.stats import norm

from p141core import DATA, P, MAN, ROOT, SUB, TOL, csv_rows, composition, dual_identity, identity, p116_identity, read, save, sha, table, vocab

H = P[116]


def source_panel():
    from request_state_manager import stream
    hist={r["target_id"]:r for r in read(H/"manifests/test_targets.json")}
    outcomes=defaultdict(list)
    effect=defaultdict(dict)
    for s in read(H/"data/test/pools.json"):
        if s["policy"] in ("C2","C0"):
            effect[s["target_id"]][(s["policy"],s["seed"])]=sum(r["joint"] for r in s["rows"])/8
        if s["policy"]!="C2":continue
        outcomes[s["target_id"]].extend(s["rows"])
    categories=defaultdict(list)
    for k,r in hist.items():
        rs=outcomes[k]
        assert len(rs)==24
        ve,vg,joint=(sum(bool(x[m]) for x in rs)/len(rs) for m in ("eform_hit","gap_hit","joint"))
        cat=("joint_difficult" if min(ve,vg)<.80 and joint<.70 else
             "eform_difficult" if ve+.08<vg else "gap_difficult" if vg+.08<ve else
             "edge_support" if r["target"]<-1.8 or r["reference_gap"]>2.5 else "typical")
        categories[cat].append(r|dict(stratum=cat,history_joint=joint,history_eform=ve,history_gap=vg,
               rank=identity("P141_discovery_order|"+k)))
    for v in categories.values():v.sort(key=lambda x:x["rank"])
    panel=[]
    while len(panel)<50:
        for name,l in sorted(categories.items()):
            if l and len(panel)<50:panel.append(l.pop(0))
    assert len(panel)==len({composition(r["composition"]) for r in panel})
    validate=panel[:12]
    test=panel[12:50]
    # Actual response conditions are generated in separate rows, using the same request RNG at all intervention settings.
    for r in validate:
        assert -2.25<=r["target"]<=-.30 and 0<=r["reference_gap"]<=3.5
    save(MAN/"validation_targets.json",validate)
    save(MAN/"discovery_targets.json",test)
    paired=[]
    for k,values in effect.items():
        groups={s for _,s in values if ("C0",s) in values and ("C2",s) in values}
        if groups:paired.append(np.mean([values["C2",i]-values["C0",i] for i in groups]))
    sd=float(np.std(paired,ddof=1))
    sizes=[]
    for count in (12,38,63,125):
        for cap in (1,.5,.25):
            s=sd*cap
            za=norm.ppf(1-.05/(2*4))
            z=(.03/s)*np.sqrt(count)
            sizes.append(dict(target_groups=count,requests_per_seed=8*count,paired_sd=s,historical_sd_factor=cap,
                MDE80=(za+norm.ppf(.8))*s/np.sqrt(count),power_for_3pp=float(norm.cdf(z-za)+norm.cdf(-z-za))))
    table(MAN/"power_planning.csv",sizes)
    print("panel sizes",len(validate),len(test),"power reference SD",sd,flush=True)


def held_out():
    from prep116 import encode, from_formula
    from constraints import Grammar
    from semantic_prefix_aligner import scan
    v=vocab()
    g=Grammar(v)
    tested=[r for s in ("pilot","test") for r in read(H/f"manifests/{s}_targets.json")]
    seen_ids={r["target_id"] for r in tested}
    seen_comps={r["composition"] for r in tested}
    for r in csv_rows(H/"manifests/historical_target_conditions.csv"):
        if r["material_id"]:seen_ids.add(r["material_id"])
        if r["target_id"]:seen_ids.add(r["target_id"])
        if r["composition"]:seen_comps.add(composition(r["composition"]))
    # Cohort B from P116 already excluded known training/evaluation compositions and unreadable SLICES.
    eligible={r["target_id"]:r for r in csv_rows(H/"manifests/target_admission_ledger.csv")
              if r["status"]=="PASS" and r["category"]=="B" and r["target_id"] not in seen_ids and r["composition"] not in seen_comps}
    indexed={}
    for p in sorted((H/"data/source").glob("page_???.json")):
        meta=read(p.with_suffix(".receipt.json"))
        assert sha(p)==meta["sha256"]
        for row in read(p)["data"]:
            if row["id"] in eligible:
                indexed[row["id"]]=(row["attributes"],p,meta["sha256"])
    choices={}
    for k in sorted(indexed,key=lambda u:identity("P145_HOLDOUT_20261202|"+u)):
        group=eligible[k]["composition"]
        if group not in choices:choices[group]=k
    ids=list(choices.values())[:160]
    out=[]
    problems=[]
    with ProcessPoolExecutor(max_workers=8) as pool:
        for material,status,result in pool.map(encode,((k,indexed[k][0]) for k in ids),chunksize=2):
            if status!="PASS":
                problems.append(dict(id=material,status=status))
                continue
            seq,cif,system=result
            attrs,p,h=indexed[material]
            eform=float(attrs["_alexandria_formation_energy_per_atom"]);gap=float(attrs["_alexandria_band_gap"])
            assert -2.25<=eform<=-.30 and 0<=gap<=3.5 and "pbe" in attrs["_alexandria_xc_functional"].lower()
            ts=[v[w] for w in seq.split()]
            n=next(x for x in scan(g,ts+[v["<"]]) if x.role=="second")
            prompt=ts[:n.position-1]+[v["0"]]
            comp=eligible[material]["composition"]
            assert from_formula(attrs["chemical_formula_reduced"])==composition(list(n.atoms))==comp
            out.append(dict(target_id=material,composition=comp,system=system,atom_symbols=list(n.atoms),
                prompt=prompt,prompt_sha256=identity(repr(prompt)),target=eform,reference_gap=gap,cif_sha256=identity(cif),reference_cif=cif,
                source_path=str(p),source_sha256=h,source_version=attrs["last_modified"],
                known_corpus_composition_excluded=True,not_a_P116_tested_target=True))
    assert len({r["composition"] for r in out})==len(out)
    assert not {r["composition"] for r in out}&seen_comps
    # Output write-once; only count/hash disclosed outside the Final directory.
    dest=SUB[145]/"final_holdout_sealed.json"
    save(dest,out)
    table(SUB[145]/"final_admission_failures.csv",problems,["id","status"])
    save(MAN/"holdout_lock.json",dict(n=len(out),sha256=sha(dest),status="SEALED_NOT_EVALUATED",reserved_pool=len(eligible),
          previous_target_count=len(tested),inspected_history_targets=len(seen_ids),guarded_history_compositions=len(seen_comps),
          scope="P116 archived B, distinct exact reduced composition from all indexed earlier panels and public corpora used by project",
          evaluator_training_exposure="unverified",full_external_model_training_membership="unverified",quota=160))
    print("Final targets sealed",len(out),flush=True)


if __name__=="__main__":
    import sys
    if sys.argv[1]=="discovery":source_panel()
    elif sys.argv[1]=="holdout":held_out()
