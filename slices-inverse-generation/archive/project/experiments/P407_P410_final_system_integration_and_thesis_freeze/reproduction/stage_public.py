"""Stage the authorized public P407–P410 increment without modifying the prior archive."""
from pathlib import Path
from collections import Counter
import argparse
import csv
import hashlib
import runpy
import subprocess
import re
import sys

ROOT=Path(__file__).resolve().parents[1]
PROJECT=ROOT.parents[1]
REF="0e1fb2abe372071b870a021aa94272eb3bb5f5f7"
PUBLIC_DIR=Path("archive/project/experiments")/ROOT.name
GIT_REMOTE="https://github.com/du17183/slices-inverse-generation.git"
ALLOW_ROWS={
    "P407_Data_Overlap_Audit.csv","P407_Frozen_Component_Registry.csv",
    "P408_Four_Arm_Manifest.csv","P408_Fixed_Request_Results.csv",
    "P408_Fixed_Budget_Results.csv","P408_End_to_End_Runtime.csv",
    "P408_Interaction_Analysis.csv","P408_Paired_Effects.csv","P408_Per_Checkpoint.csv",
    "P408_Request_Failure_And_Status_Counts.csv","P408_D4_Selection_Reason_Counts.csv",
    "P409_Budget_Sensitivity.csv","P409_Structure_Size_Analysis.csv","P409_Paired_Effects.csv",
    "P409_Timing_Distribution.csv","P409_Memory_Analysis.csv","P409_Cold_Warm_Results.csv","P409_Extended_Phase_Probe.csv",
}
PRIVATE_ROWS={"P410_Numerical_Consistency.csv"}
SAFE_SOURCE={".py",".sh"}
SAFE_DOC={".md",".pdf",".svg",".png",".csv",".tex"}

def digest(b):
    return hashlib.sha256(b).hexdigest()

def pub(root, repo, sanitizer):
    def git(*args):
        return subprocess.run(("git","-C",str(repo),*args),text=True,capture_output=True,check=True).stdout.strip()
    assert git("rev-parse","HEAD")==REF
    assert git("remote","get-url","origin")==GIT_REMOTE
    assert not git("status","--porcelain"),"The publication worktree must be clean"
    dest=repo/PUBLIC_DIR
    assert not dest.exists()
    scan=runpy.run_path(str(sanitizer))
    credential,redact=scan["credential"],scan["redact"]
    indexed=[]
    with (root/"SHA256SUMS").open() as fh:
        seal={relative:h for line in fh if line.strip() for h,relative in (line.strip().split("  ",1),)}
    def stage(src, data=None):
        p=root/src
        if data is None:
            origin=p.read_bytes()
            assert digest(origin)==seal[str(src)],src
            if p.suffix not in {".png",".pdf"}:
                s=origin.decode("utf-8")
                assert not credential(s),src
                s=redact(s).replace("\r\n","\n")
                assert not credential(s) and "@ATTACHMENTS@" not in s,src
                if src.name.endswith(".csv") and src.parts[0] in {"P409_performance_robustness","P410_final_thesis_experiments"}:
                    lines=list(csv.DictReader(s.splitlines()))
                    for x in lines:
                        if "case" in x and ":" in str(x["case"]):
                            x["case"]="case-"+digest(x["case"].encode())[:12]
                        if "receipt" in x:
                            x["receipt"]=""
                    if lines:
                        import io
                        b=io.StringIO()
                        w=csv.DictWriter(b,fieldnames=list(lines[0]),lineterminator="\n")
                        w.writeheader()
                        w.writerows(lines)
                        s=b.getvalue()
                data=("\n".join(line.rstrip() for line in s.split("\n"))).encode()
            else:
                data=origin
            before=digest(origin)
        else:
            before=None
        if len(data)>25*1024*1024:
            raise ValueError(f"Unexpected large public payload {src}")
        result=dest/src
        result.parent.mkdir(parents=True,exist_ok=True)
        assert not result.exists()
        result.write_bytes(data)
        indexed.append(dict(path=str(src),public_sha256=digest(data),local_sha256=before,bytes=len(data)))

    accepted=[]
    inputs=[root/"README.md"]
    for folder in root.iterdir():
        if folder.name in {"src","reproduction","manifests","figures","tables"} or folder.name.startswith(("P407_","P408_","P409_","P410_")):
            inputs.extend(folder.rglob("*"))
    for file in sorted(inputs):
        if not file.is_file() or file.is_symlink():
            continue
        src=file.relative_to(root)
        top=src.parts[0]
        if top in {"raw","runtime","logs"} or "__pycache__" in src.parts or "qa" in src.parts:
            continue
        if file.name in PRIVATE_ROWS or file.name=="P407_Target_Manifest.csv":
            continue
        show=(top=="src" and file.suffix in SAFE_SOURCE
              or top=="reproduction" and file.name in ("check_delivery.py","check_replay_math.py","figure_qa.sh")
              or top=="manifests" and file.name in ("timing_attribution_addendum.md","metric_cost_addendum.md","frozen_system.json","analysis_scope.md")
              or top in {"figures","tables"} and file.suffix in SAFE_DOC and ".alignment." not in file.name
              or top.startswith("P410_") and file.suffix in {".csv",".md"}
              or top.startswith(("P407_","P408_","P409_")) and (file.suffix==".md" or file.name in ALLOW_ROWS)
              or len(src.parts)==1 and file.name=="README.md")
        if show:
            accepted.append(src)
    for src in accepted:
        stage(src)
    stage(Path("PUBLIC_SCOPE.md"),("""# Public reproduction scope

The public increment contains source, aggregate results, thesis chapter and manuscript figures.
The private evidence package retains individual target manifests, raw SLICES and CIF inputs and outputs, per-candidate solver receipts,
unredacted process logs, machine paths, caches and model assets. The existing checkpoint Releases follow their original scope.
The public hash list covers the publication bytes. The private seal remains an independent verification record.
""").encode())
    stage(Path("LOCAL_SEAL.sha256"),(digest((root/"SHA256SUMS").read_bytes())+"  private-SHA256SUMS\n").encode())
    (dest/"PUBLIC_SHA256SUMS").write_text("".join(f"{r['public_sha256']}  {r['path']}\n" for r in indexed))
    with (root/"logs/publication_index.csv").open("x",newline="") as f:
        out=csv.DictWriter(f,fieldnames=list(indexed[0]))
        out.writeheader()
        out.writerows(indexed)
    readme=repo/"README.md"
    old=readme.read_text()
    point="## Final system"
    assert old.count(point)==1
    path=PUBLIC_DIR.as_posix()
    update=f"""## Frozen C2 + B3 system and thesis evidence

C2 and B3 are the two frozen algorithm contributions. The P407–P410 four-arm integration uses 32 targets from the archived P116 test set and three frozen checkpoints. Current P96 reconstruction times come from paired CPU runs. Equal-budget and end-to-end throughput are explicitly labeled as service-time replay. D4 remains the fixed selection module.

[Experiment archive]({path}/README.md) · [Thesis Chapter 5]({path}/P410_final_thesis_experiments/P410_Thesis_Chapter_5.md) · [Public SHA256]({path}/PUBLIC_SHA256SUMS)

"""
    readme.write_text(old.replace(point,update+"## P115 generation and selection system"))
    print("Publication candidates:",len(indexed),"files,",sum(r["bytes"] for r in indexed),"bytes")

if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("repo",type=Path)
    ap.add_argument("published_sanitizer",type=Path)
    ns=ap.parse_args()
    pub(ROOT,ns.repo,ns.published_sanitizer)
