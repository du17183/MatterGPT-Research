"""Audit the pushed GitHub tree and SHA256 for the public increment."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import base64
import hashlib
import json
import subprocess
import sys
from urllib.parse import quote

REPO="du17183/slices-inverse-generation"
SOURCE=Path(__file__).resolve().parents[1]
REL=Path("archive/project/experiments")/SOURCE.name

def git(repo,*args):
    return subprocess.check_output(("git","-C",str(repo),*args))

def api(route):
    return json.loads(subprocess.check_output(("gh","api",f"repos/{REPO}/{route}")))

def main(repo,expected):
    assert api("git/ref/heads/main")["object"]["sha"]==expected
    committed=api(f"commits/{expected}")
    assert committed["sha"]==expected
    commit_tree=committed["commit"]["tree"]["sha"]
    folder=commit_tree
    for seg in REL.parts:
        api_tree=api(f"git/trees/{folder}")
        folder=next(r["sha"] for r in api_tree["tree"] if r["type"]=="tree" and r["path"]==seg)
    remote={r["path"]:r["sha"] for r in api(f"git/trees/{folder}?recursive=1")["tree"] if r["type"]=="blob"}
    assert remote
    expected_objects={}
    for line in git(repo,"ls-tree","-r",expected,str(REL)).decode().splitlines():
        meta,path=line.split("\t",1)
        expected_objects[str(Path(path).relative_to(REL))]=meta.split()[2]
    assert expected_objects==remote
    uploaded=repo/REL
    manifest={}
    for line in (uploaded/"PUBLIC_SHA256SUMS").read_text().splitlines():
        h,p=line.split("  ",1)
        manifest[p]=h
    files = ["::repo-readme::", "README.md", "PUBLIC_SHA256SUMS", "PUBLIC_SCOPE.md",
             "P415_final_contribution_decision/P415_GO_STOP_Decision.md",
             "P415_final_contribution_decision/P415_Strong_Baseline_Results.csv",
             "P415_final_contribution_decision/P415_Fixed_Budget_Results.csv",
             "P414_independent_online_confirmation/P414_GO_STOP_Decision.md",
             "figures/Fig01_saving_diversity.pdf", "src/P412_Early_Stopping_Algorithms.py"]
    def verify(key):
        path="README.md" if key=="::repo-readme::" else str(REL/key)
        r=api(f"contents/{quote(path)}?ref={expected}")
        data=base64.b64decode(r["content"])
        h=hashlib.sha256(data).hexdigest()
        local=(repo/"README.md") if key=="::repo-readme::" else (uploaded/key)
        assert h==hashlib.sha256(local.read_bytes()).hexdigest()
        if key in manifest:
            assert h==manifest[key]
        return dict(path=path,sha256=h,bytes=len(data))
    with ThreadPoolExecutor(max_workers=4) as pool:
        details=list(pool.map(verify,files))
    report=dict(status="PASS",commit=expected,tree=folder,public_files_verified_via_git_objects=len(remote),
                public_files_byte_verified=details,html_url=committed["html_url"])
    (SOURCE/"logs/github_verification.json").write_text(json.dumps(report,indent=2)+"\n")
    print("Verified",expected,len(remote),"remote Git file objects and",len(details),"direct byte hashes")

if __name__=="__main__":
    main(Path(sys.argv[1]),sys.argv[2])
