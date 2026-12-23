"""Select fixed independent 128-group screen, strictly separated from P159 and Final."""
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from prep116 import from_formula,finite
from panel159 import task
from core159 import *

novel=128
s=ROOT/"S6_quality_noninferiority"

def main():
    old=[p for p in gzip_rows(HD/"dataset_A_snapshot.jsonl.gz")]
    forbidden={r["composition"] for r in old}
    forbidden.update(r["comp"] for r in csv_rows(P158/"P154_N05_independent_active_learning/Independent_Exact_Manifest.csv"))
    forbidden.update(from_formula(r["composition"]) for r in csv_rows(P[116]/"manifests/target_admission_ledger.csv") if r["category"]=="B")
    forbidden.update(from_formula(r["composition"]) for r in csv_rows(P[116]/"manifests/historical_target_conditions.csv") if r.get("composition"))
    trace=[]
    for p in (P159/"manifests/selected_targets.json",P153/"manifests/codec_panel.json",P146/"manifests/discovery64.json",
               HM/"validation_targets.json",HM/"discovery_targets.json",
               P[116]/"manifests/pilot_targets.json",P[116]/"manifests/test_targets.json"):
        forbidden.update(x["composition"] for x in read(p))
        trace.append(dict(path=str(p),sha256=sha(p)))
    hist_ids={r["material"] for r in old}
    hist_sha={r["cif_sha"] for r in old}
    source=defaultdict(list)
    fs=list(csv_rows(P[116]/"manifests/historical_coverage.csv"))
    for split in ("val","test"):
        rel=f"repositories/SLICES/data/mp20/{split}.csv"
        p=EXP.parent/rel
        row=next(r for r in fs if r["source"]==rel and "whole MP-20" in r["kind"])
        assert sha(p)==row["sha256"]
        for i,r in enumerate(csv_rows(p)):
            c=from_formula(r["pretty_formula"])
            if c in forbidden or r["material_id"] in hist_ids or identity(r["cif"]) in hist_sha:continue
            e,g=finite(r["formation_energy_per_atom"]),finite(r["band_gap"])
            if e is None or g is None or not (-2.25<=e<=-.30 and 0<=g<=3.5):continue
            source[c].append((i,r|dict(subset=split,source=rel,condition=[e,g])))
        trace.append(dict(path=rel,sha256=row["sha256"]))
    admitted=defaultdict(list)
    rejections=[]
    pool=sorted(source.items(),key=lambda p:identity("P159-S6 fresh|"+p[0]))[:512]
    with ProcessPoolExecutor(max_workers=16) as p:
        for q,errs in p.map(task,pool,chunksize=4):
            rejections.extend(errs)
            if not q:continue
            q["target_id"]=q["target_id"].replace("P159_","P159S_")
            admitted[q["size_stratum"],q["property_stratum"],q["high_density"],q["high_multiedge"]].append(q)
    rows=[]
    while len(rows)<novel and any(admitted.values()):
        for k,q in sorted(admitted.items()):
            if q and len(rows)<novel:rows.append(q.pop(0))
    assert len(rows)==len({r["composition"] for r in rows})==novel
    assert not {r["composition"] for r in rows}&forbidden
    save(MAN/"fresh_screen.json",rows)
    table(s/"P159S6_Independent_Target_Manifest.csv",[{k:v for k,v in r.items() if k!="source_reference_tokens"} for r in rows])
    table(s/"Rejected_Targets.csv",rejections,["group","id","reason"])
    save(MAN/"fresh_screen_receipt.json",dict(n=novel,blocked_compositions=len(forbidden),status="PASS",sources=trace,
         old_final_access=False,design="new independent screening, can be underpowered for confirmation"))
    print("new independent groups",len(rows),flush=True)

if __name__=="__main__":main()
