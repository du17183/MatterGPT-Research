"""Create a private byte seal after measured outputs, statistics and visual QA are stable."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib

R=Path(__file__).resolve().parents[1]
MARK=R/"SHA256SUMS"

def digest(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda:f.read(1048576),b""):
            h.update(chunk)
    return h.hexdigest()

def include(p):
    rel=p.relative_to(R)
    if p==MARK or "__pycache__" in rel.parts or not p.is_file() or p.is_symlink():
        return False
    if rel.parts[0]=="runtime":
        return p.name in {"worker_launch.json","startup.json","template.log","worker.log"}
    if rel.parts[0]=="logs" and (p.name.startswith("github_") or p.name.startswith("publication_")):
        return False
    return True

def seal():
    assert not MARK.exists()
    assert (R/"manifests/run_end.json").is_file()
    assert (R/"figures/qa/review.png").is_file()
    paths=sorted(p for p in R.rglob("*") if include(p))
    with MARK.open("x") as f,ThreadPoolExecutor(max_workers=6) as executor:
        for p,sha in zip(paths,executor.map(digest,paths),strict=True):
            f.write(f"{sha}  {p.relative_to(R)}\n")
    print("Wrote private seal",len(paths),"files",digest(MARK))

if __name__=="__main__":
    seal()
