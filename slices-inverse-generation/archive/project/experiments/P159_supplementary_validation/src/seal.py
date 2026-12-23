"""Create reproducible stage and study file digests after all writers finish."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib
import os

ROOT=Path(__file__).resolve().parents[1]

def digest(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda:f.read(262144), b""):
            h.update(block)
    return h.hexdigest()

def walk(base):
    for d, folders, names in os.walk(base,followlinks=False):
        folders[:] = sorted(x for x in folders if x != "__pycache__")
        for n in sorted(names):
            p=Path(d)/n
            if n != "SHA256SUMS" and p.is_file():
                yield p

def deposit(base, hashes, include_child_manifests):
    files=sorted(p for p in hashes if p.is_relative_to(base))
    if include_child_manifests:
        files=sorted(set(files)|{p for p in base.glob("S*/SHA256SUMS")})
    final=base/"SHA256SUMS"
    temp=final.with_suffix(".partial")
    with temp.open("x") as f:
        for p in files:
            h=hashes.get(p) or digest(p)
            f.write(h+"  "+p.relative_to(base).as_posix()+"\n")
    assert not final.exists()
    temp.rename(final)
    return len(files)

items=sorted(walk(ROOT))
with ThreadPoolExecutor(max_workers=16) as worker:
    output=dict(zip(items,worker.map(digest,items),strict=True))
for stage in sorted(p for p in ROOT.glob("S[0-7]_*") if p.is_dir()):
    print(stage.name,deposit(stage,output,False))
print("root paths",deposit(ROOT,output,True))
