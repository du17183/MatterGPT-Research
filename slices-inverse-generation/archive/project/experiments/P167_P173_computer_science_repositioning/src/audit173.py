"""Verify all critical old inputs and preserve the inherited experiment inventory."""
from collections import Counter
from core173 import *
from core166 import entries

H=next(ROOT.glob("P167_*"))
selected={
105:["reports/P105_final_decision.md","reports/P105_estimator_comparison.md","reports/P105_finite_mass_results.csv","reports/P105_reva_vs_ecml_mathematics.md"],
107:["src/kv_cache_compaction.py"],
108:["inference/scheduler_interface.py","inference/scheduler_config.json"],
109:["reports/P109_GO_STOP_Decision.md","manifests/pilot_pairs.json","manifests/test_pairs.json",
     "data/pilot_logits.npz","data/test_logits.npz"],
110:["reports/P110_GO_STOP_Decision.md","src/completion.py","data/pilot/generation_receipt.json","data/test/generation_receipt.json"],
113:["data/test/pools.json","data/test/generated.json"],
115:["src/analyze115.py"],
116:["data/test/pools.json","data/test/generated.json"],
96:["src/reconstruction_backend.py","src/matrix_solver.py"],
147:["P153_Algorithm_Comparison.csv","P153_GO_STOP_Decision.md","data/codec_rows.jsonl.gz","manifests/codec_training_data_identity.json"],
154:["P158_GO_STOP_Decision.md","P157_N03L_delayed_value_guided_search/Budget_Oracle_Comparison.csv"],
63:["README.md","reports/P63_final_decision.md"],
62:["README.md"],
159:["P159_GO_STOP_Decision.md"],
}
pins={}
def selfcheck():
    for l in (MAN/"plan.sha256").read_text().splitlines():
        digest,name=l.split(maxsplit=1)
        assert sha(ROOT/name)==digest
    for path in MAN.glob("*addendum.sha256"):
        digest,name=path.read_text().split()
        assert sha(ROOT/name)==digest

def add(p,digest=None,role="local"):
    p=Path(p).resolve()
    actual=sha(p)
    if digest is not None:
        assert actual==digest,p
    pins[str(p)]=dict(path=str(p),sha256=actual,origin=role)

def run():
    selfcheck()
    for f in ("manifests/P0_P159_Historical_Index.csv","manifests/Frozen_Input_Identity.csv",
              "P166_All_10_Directions_Results.md","P166_GO_STOP_Decision.md","P166_Compute_Cost_Summary.md",
              "P166_Algorithm_Comparison.csv","P166_Historical_Overlap_Audit.md"):
        p=checked(OLD,f)
        add(p,entries(OLD)[f],"P166 frozen closure")
    prior=csv_rows(OLD/"manifests/Frozen_Input_Identity.csv")
    for q in prior:
        add(q["path"],q["sha256"],q["scope"])
    f=csv_rows(OLD/"manifests/P0_P159_Historical_Index.csv")
    vals=[]
    for row in f:
        prior_dir=Path(row["path"])
        candidate_readme=next((prior_dir/name for name in ("README.md","P146_README.md") if (prior_dir/name).is_file()),None)
        summary=""
        title=""
        if candidate_readme:
            lines=candidate_readme.read_text(errors="replace").splitlines()
            title=next((l.lstrip("# ") for l in lines if l.startswith("#")),"")
            summary=next((l.strip()[:380] for l in lines if l.strip() and not l.startswith(("#","|","-"))),"")
        q=dict(row,historical_title=title,readme=str(candidate_readme or ""),abstract=summary,
               reviewed="INDEX_AND_REPORT" if candidate_readme else "INDEX")
        if row["decision"]:
            p=Path(row["decision"])
            if p.is_file():
                assert sha(p)==row["decision_sha"],p
                q["reviewed"]="INDEX_AND_DECISION_SHA"
        vals.append(q)
    for r in csv_rows(OLD/"P166_Algorithm_Comparison.csv"):
        p=checked(OLD,r["evidence"])
        add(p,entries(OLD)[r["evidence"]],"P166 individual direction report")
        lines=p.read_text().splitlines()
        assert any(r["status"] in l for l in lines)
        vals.append(dict(path=str(p.parent),phase="160–166",status=r["status"],decision=str(p),
                         decision_sha=sha(p),decision_excerpt=r["most_direct_result"],historical_title=r["name"],
                         reviewed="SOURCE_REPORT_AND_DATA_PINNED",readme=str(p)))
    # Source, configuration and archived evaluation data. Explicit relative paths exclude the old sealed Final.
    for i,names in selected.items():
        base=phase(i)
        for name in names:
            p=checked(base,name)
            add(p,entries(base)[name],f"P{i} active audit")
    candidates=[
     "P159S_End_to_End_Timing.csv","S5_end_to_end_pipeline/P96_Worker_Job_Receipts.csv",
     "S5_end_to_end_pipeline/Per_Target_Qualified_Results.csv","S5_end_to_end_pipeline/P159S5_Critical_Path_Analysis.md",
     "S5_end_to_end_pipeline/CPU_Resource_Times.csv",
    ]
    for block in range(5):
        for arm in ("BWC","E1C","E2"):
            candidates.extend(f"data/e2e_split{block}_{arm}/{s}" for s in ("generated.json","evaluation/work/endpoint_records.json","system_cold_receipt.json"))
    for name in candidates:
        add(checked(PS,name),entries(PS)[name],"P159-S phase and request identities")
    for scope in ("pilot","test"):
        base=phase(110)
        receipt=read(checked(base,f"data/{scope}/generation_receipt.json"))
        for r in receipt["resources"]:
            if Path(r["path"]).name.startswith("C2_") and "_g_" not in r["path"]:
                add(checked(base,r["path"]),r["sha256"],"P110 raw sampled logits")
                add(checked(base,r["records"]),r["records_sha256"],"P110 sampled requests")
    table(H/"P0_P166_Registry.csv",vals)
    table(MAN/"Frozen_Inputs.csv",sorted(pins.values(),key=lambda x:x["path"]))
    gt("history",dict(inventory=len(vals),old_phase_dirs=len(f),prior_deps=len(prior),
                      direct=len(pins),no_old_final_read=True,status="PASS"))

def post():
    selfcheck()
    prior=csv_rows(MAN/"Frozen_Inputs.csv")
    rows=[]
    for r in prior:
        a=sha(r["path"])
        assert a==r["sha256"],r["path"]
        rows.append(r|dict(post_sha256=a,status="MATCH"))
    table(MAN/"Frozen_Inputs_Postcheck.csv",rows)

if __name__=="__main__":
    assert_cpu()
    (run if sys.argv[1]=="run" else post)()
