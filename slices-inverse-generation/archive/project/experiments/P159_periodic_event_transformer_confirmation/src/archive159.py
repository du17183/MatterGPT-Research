"""Verify sources and every completed arm's requests/CIF before sealing P159."""
import hashlib
from pathlib import Path
import os,platform,sys,importlib.metadata
from core159 import ROOT,DATA,MAN,EXP,P146,P153,P158,read,save,sha,table

REQ=("READMe","Architecture_and_Encoding_Report","C2_Compatibility_Report","Fair_Baseline_Audit",
     "Quality_Noninferiority_Report","CPU_Reconstruction_Bottleneck","Training_Profiler_Report",
     "Algorithm_Complexity_Derivation","Algorithm_Ablation_Results","Literature_Novelty_Audit",
     "Claim_Evidence_Matrix","Compute_Cost_Summary","GO_STOP_Decision","Optional_P160_Confirmation_Protocol")
RECSV=("Independent_Target_Manifest","Independent_Quality_Results","Model_Decode_Efficiency",
       "Backbone_Call_Comparison","Batch_Size_Comparison","End_to_End_Timing","Qualified_Unique_Throughput")
for s in REQ:
    name="README" if s=="READMe" else s
    assert (ROOT/("P159_"+name+".md")).is_file(), name
for s in RECSV:assert (ROOT/("P159_"+s+".csv")).is_file(),s
s=read(MAN/"p159_final_status.json")
seen=set()
all_requests=0
all_cif=0
rejected=0
targets=set()
for arm in s["completed_arms"]:
    d=DATA/f"quality_cpu_{arm}"
    t=(d/"generated.json")
    req=read(t)
    a={r["record_id"]:r for r in req}
    loc=d/"evaluation/work/endpoint_records.json"
    out={r["row_id"]:r for r in read(loc)}
    assert len(a)==len(out)==2048 and a.keys()==out.keys()
    assert not seen&a.keys()
    seen.update(a)
    assert read(d/"pipeline_wall_receipt.json")["engine"]=="CPU"
    for rr in out.values():
        g=rr["geometry"]
        if g.get("cif_sha256"):
            p=g["cif"]
            if p is None:
                # P96 keeps this raw candidate but intentionally withholds its public selected path.
                assert not g["valid"] and g["status"]=="GEOMETRY_REJECTED"
                folder=Path(g["source_path"]).parent/"structures"
                matched=[p for p in folder.glob("*.cif") if sha(p)==g["cif_sha256"]]
                assert len(matched)==1,(rr["row_id"],folder)
                rejected+=1
            else:
                assert sha(p)==g["cif_sha256"],rr["row_id"]
            all_cif+=1
    all_requests+=len(out)
assert all_requests==s["requests"]
sources=[]
files=[P153/"SHA256SUMS",P158/"SHA256SUMS",P153/"src/train_codec153.py",P153/"src/codecs153.py",P146/"manifests/final_scope.md"]
for p in read(MAN/"frozen_baselines.json").values():
    assert sha(p["path"])==p["sha256"]
    files.append(Path(p["path"]))
assert not any("final_holdout_sealed" in x.name for x in files)
for p in files:
    sources.append(dict(path=str(p),bytes=p.stat().st_size,sha256=sha(p)))
table(MAN/"P159_Source_Identities.csv",sources)
save(MAN/"P159_Delivery_Validation.json",dict(requested_root_reports=len(REQ)+len(RECSV),validated_raw_requests=all_requests,
     validated_cif_identities=all_cif,validated_rejected_raw_cif_identities=rejected,historical_frozen_baseline_weights=4,dependencies=sources,final_read=False,
     version={j:importlib.metadata.version(j) for j in ("torch","scikit-learn","tokenizers","numpy","pymatgen")},
     user_host=platform.node(),status="PASS",hash_algorithm="SHA256"))
print(all_requests,all_cif,rejected,flush=True)
