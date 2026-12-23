"""Check the directional reports, resource accounting, and primary arm identities."""
from core153 import *
from collections import Counter
from pathlib import Path

def main():
    table0=list(csv_rows(ROOT/"P153_Algorithm_Comparison.csv"))
    assert len(table0)==10 and len({r["direction"] for r in table0})==10
    assert sum(r["formal_confirmation"]=="True" for r in table0)==0
    assert len(list(ROOT.glob("P153_*")))==16
    required=("Historical_Audit.md","Literature_Review.md","Algorithm_Design.md","Experiment_Protocol.md","Data_Manifest.csv","Implementation.md",
              "Unit_Test_Results.md","Training_Curves.csv","Pilot_Results.md","Strong_Baseline_Comparison.csv","Ablation_Results.md","Compute_Cost.md","GO_STOP_Decision.md")
    for p in SEC.values():
        for n in required:assert (p/n).stat().st_size>0,(p,n)
    d=[read(p) for p in MAN.glob("*_lease_receipt.json")]
    assert d and all(r["exit"]==0 and not r["after"] and not r["after_error"] for r in d)
    cost=sum(r["gpu_h"] for r in d);assert 0<cost<32
    q=read(MAN/"frozen_dependencies.json")
    assert q["final"]==160 and not q["accessed_final_target_payload"]
    for p,h in q["frozen_sources"].items():assert sha(p)==h
    counts={}
    for e,n in (("codec_pilot",1024),("edit_pilot",512)):
        x=read(DATA/e/"generated.json")
        k=Counter(r["policy"] for r in x)
        assert len(x)==n and len(set(k.values()))==1 and len(k)==4
        assert len({r["record_id"] for r in x})==n
        a={r["request_id"]:r["tape_sha256"] for r in x}
        assert len(a)==n//4 and all(r["tape_sha256"]==a[r["request_id"]] for r in x)
        counts[e]=k
    save(MAN/"verified_delivery.json",dict(status="PASS",directions=len(table0),states=Counter(r["status"] for r in table0),n_reports=16,
         gpu_h=cost,leases=len(d),current_gpu_released=True,confirmations=0,final_sealed=160,requests=counts))
    print(read(MAN/"verified_delivery.json"),flush=True)
if __name__=="__main__":main()
