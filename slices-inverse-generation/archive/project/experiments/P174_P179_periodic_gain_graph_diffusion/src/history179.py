"""Authenticate inherited audit inventory and the concrete PGD-Diff inputs."""
from core179 import *

def input_list():
    audit=checked(OLD,"manifests/Frozen_Inputs_Postcheck.csv")
    by={r["path"]:dict(path=r["path"],sha256=r["sha256"],scope="historical P167–P173 inherited identity") for r in csv_rows(audit)}
    def auth(base,rel,why):
        p=checked(base,rel)
        h=sha(p)
        if str(p) in by:
            assert by[str(p)]["sha256"]==h
        by[str(p)]=dict(path=str(p),sha256=h,scope=why)
    for rel in ("data/history.json","P173_GO_STOP_Decision.md","P173_Historical_Overlap_Audit.csv","P173_CPU_Prototype_Results.csv",
                "P167_historical_research_map/P0_P166_Registry.csv"):
        auth(OLD,rel,"P173 readout and consolidated registry")
    for rel in ("P166_All_10_Directions_Results.md","P166_Periodic_Graph_Isomorphism_Analysis.md",
                "P166_Completion_Counting_Analysis.md","P166_Incremental_Reconstruction_Analysis.md"):
        auth(V166,rel,"N11–N20 historical algorithm evidence")
    for n,rels in {
        60:("README.md","reports/P60_decision.md","reports/P60_diffusion_objective.md","reports/P60_event_representation.md","reports/P60_equal_compute_comparison.md","manifests/official_commits.json"),
        61:(),
        109:("reports/P109_GO_STOP_Decision.md",),
        110:("reports/P110_GO_STOP_Decision.md",),
        119:("P119_Final_Decision.md",),
        123:("P123_Multi_Edge_Analysis.md","P123_Data_Pipeline_Audit.md","src/replay123.py"),
        124:("P124_Coordinate_Gauge_Audit.md","P124_GO_STOP_Decision.md","src/gauge124.py","data/gauge_records.jsonl.gz"),
        147:("data/codec_rows.jsonl.gz","manifests/codec_training_data_identity.json","P153_Algorithm_Comparison.csv"),
        154:("P158_GO_STOP_Decision.md","P157_N03L_delayed_value_guided_search/Budget_Oracle_Comparison.csv"),
        159:("manifests/gate0_codec.json","src/encoding159.py","P159_GO_STOP_Decision.md","P159_Contribution_Boundary.md"),
    }.items():
        for rel in rels:
            base=prior(n)
            auth(base,rel,f"P{n} active view")
    b=next(EXP.glob("P61C_*"))
    for p in ("README.md","reports/P61C_joint_probability_formulation.md","reports/P61C_novelty_boundary.md",
              "reports/P61C_equal_compute_comparison.md","src/joint61.py"):
        auth(b,p,"P61C comparator")
    ps=EXP/"P159_supplementary_validation"
    for p in ("P159S_GO_STOP_Decision.md","P159S_End_to_End_Timing.csv","S5_end_to_end_pipeline/P96_Worker_Job_Receipts.csv"):
        auth(ps,p,"P159S equal-compute and cold P96 evidence")
    # Raw code pinned beyond artifact SHA manifests.
    source=PROJ/"repositories/SLICES-v4.0.2/src/slices/core.py"
    by[str(source)]=dict(path=str(source),sha256=sha(source),scope="frozen native strategy-4 parser and checker")
    return by

def run():
    h=input_list()
    checked_rows=[]
    for path,r in sorted(h.items()):
        assert sha(path)==r["sha256"],path
        checked_rows.append(r)
    table(MAN/"Frozen_Input_Identity.csv",checked_rows)
    registry=csv_rows(OLD/"P167_historical_research_map/P0_P166_Registry.csv")
    tail=csv_rows(OLD/"P173_CPU_Prototype_Results.csv")
    table(PHASE[174]/"P0_P173_Research_Registry.csv",
          [dict(phase=x["phase"],scope=x.get("historical_title"),status=x["status"],source=x["path"],decision=x["decision"]) for x in registry]+
          [dict(phase="167–173",scope=a["problem"],status=a["result"],source=str(OLD),decision=a["obstacle"]) for a in tail])
    save(DATA/"history.json",dict(inherited=len(registry),P167_173=len(tail),verified=len(checked_rows),old_final_read=False))

def post():
    rows=[]
    for r in csv_rows(MAN/"Frozen_Input_Identity.csv"):
        s=sha(r["path"])
        assert s==r["sha256"]
        rows.append(r|dict(post_sha256=s,status="MATCH"))
    table(MAN/"Frozen_Postcheck.csv",rows)

if __name__=="__main__":
    cpu()
    (run if sys.argv[1]=="run" else post)()
