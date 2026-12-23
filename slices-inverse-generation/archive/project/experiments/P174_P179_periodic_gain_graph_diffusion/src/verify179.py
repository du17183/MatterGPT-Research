"""Contract-level consistency checks for P174–P179 and file identities."""
import ast
import re
from collections import Counter
from core179 import *

FROZEN_DOCS=("prereg.sha256","chart_diagnostic_addendum.sha256")

def inputs():
    for name in FROZEN_DOCS:
        for s in (MAN/name).read_text().splitlines():
            x,y=s.split(maxsplit=1)
            assert x==sha(ROOT/y.strip())
    post=csv_rows(MAN/"Frozen_Postcheck.csv")
    assert len(post)==read(DATA/"history.json")["verified"]
    assert all(r["status"]=="MATCH" and r["post_sha256"]==r["sha256"] for r in post)

def check_reports():
    text=(MAN/"user_protocol.md").read_text()
    root=text.split("# 十二、最终交付",1)[1].split("# 十三、立即执行",1)[0]
    exact=re.findall(r"^\d+\. (\S+)$",root,re.M)
    assert len(exact)==23 and all((ROOT/f).is_file() or f=="SHA256SUMS" for f in exact)
    stage=text.split("# 三、P174",1)[1].split("# 八、P179",1)[0]
    phase_files=re.findall(r"^- (P17[4-8]_\w+\.(?:md|csv))$",stage,re.M)
    assert len(phase_files)==37,phase_files
    for f in phase_files:
        assert (PHASE[int(f[1:4])]/f).is_file(),f
    names=("Historical_Audit.md","Literature_Review.md","Mathematical_Definition.md","Algorithm_Design.md","Experiment_Protocol.md",
           "Data_Manifest.csv","Unit_Test_Results.csv","Training_Configuration.json","Training_Curves.csv","Generation_Results.csv",
           "Strong_Baseline_Comparison.csv","Ablation_Results.md","Compute_Cost.md","GO_STOP_Decision.md")
    for folder in PHASE.values():
        assert all((folder/n).is_file() for n in names)
    for f in ROOT.rglob("*.md"):
        if f.name=="user_protocol.md":
            continue
        for url in re.findall(r"\]\(([^\s()]+)\)",f.read_text()):
            if url.startswith(("https:","http:","#")):
                continue
            assert (f.parent/url).is_file() or url=="SHA256SUMS",(f,url)
    for p in ROOT.glob("src/*.py"):
        ast.parse(p.read_text(),filename=p.name)
    return len(exact),len(phase_files),len(names)

def evidence():
    s=read(DATA/"audit.json")
    assert s["rows"]==24324 and s["formula_leaks"]==s["cif_sha_leaks"]==0
    corpus=DATA/"Certified_Gain_Graphs.jsonl.gz"
    assert sha(corpus)==s["encoded_sha"]
    with gzip.open(corpus,"rt") as f:
        ids={x["id"] for x in map(json.loads,f)}
    assert len(ids)==s["rows"]
    rank=csv_rows(PHASE[175]/"P175_Periodic_Rank_Distribution.csv")
    assert sum(map(lambda a:int(a["count"]),rank))==s["rows"]
    ch=csv_rows(PHASE[176]/"P176_Bounded_Chart_Projection.csv")
    assert len(ch)==304 and all(r["C2"]=="True" and r["gauge_equivalence_exact"]=="True" for r in ch)
    changes={r["id"] for r in ch if r["projected_native"]!=r["original_native"]}
    restore=csv_rows(PHASE[176]/"P176_Chart_Native_Recovery_Diagnostic.csv")
    assert len(changes)==6 and {r["id"] for r in restore if r["native"]=="True"}==changes
    proof=read(DATA/"reverse_boundary.json")
    assert proof["raw_native"] is True and proof["bounded_pairs_including_frozen_zero"]==0
    p=read(DATA/"probability.json")
    assert all(z["gauge_tv_max"]<=1e-12 and z["final_conditioned_TV"]<=1e-12 for z in p["metrics"])
    for f in [ROOT/"P179_Training_Curves.csv",ROOT/"P179_Independent_Generation_Results.csv",ROOT/"P179_Crystal_Reconstruction_Results.csv"]:
        assert all(r["status"]=="NOT_RUN" for r in csv_rows(f))
    assert not any(f.suffix in (".pt",".pth",".ckpt",".safetensors",".cif") for f in ROOT.rglob("*") if f.is_file())
    assert all(int(x["GPU_h"])==0 for x in csv_rows(ROOT/"P179_CPU_Compute_Ledger.csv"))

def seal(folder):
    final=folder/"SHA256SUMS"
    with final.open("x") as out:
        for f in sorted(folder.rglob("*")):
            if f==final or not f.is_file() or "cache" in f.relative_to(ROOT).parts:
                continue
            out.write(f"{sha(f)}  {f.relative_to(folder)}\n")

if __name__=="__main__":
    cpu()
    inputs()
    a,b,c=check_reports()
    evidence()
    save(MAN/"Delivery_Verification.json",dict(status="PASS",root_files=a,
         required_phase_files=b,common_phase_files=c,stages=len(PHASE),GPU_h=0))
    for f in PHASE.values():
        seal(f)
    seal(ROOT)
