"""Seal the evidence tree, excluding disposable execution caches."""
from pathlib import Path
from hashlib import sha256
import tarfile
import sys

e,out=map(Path,sys.argv[1:])
excludes={"cache","tmp","__pycache__","scratch","nequip","matplotlib","p0-runtime","alignn-runtime"}
files=[]
for p in e.rglob("*"):
    if p.is_file() and not p.is_symlink() and p.suffix!=".pyc" and p.name not in {"SHA256SUMS","finalizer_console.log"}:
        if not excludes.intersection(p.relative_to(e).parts):
            files.append(p)
files.sort()
with (e/"SHA256SUMS").open("w") as f:
    for p in files:
        f.write(f"{sha256(p.read_bytes()).hexdigest()}  {p.relative_to(e).as_posix()}\n")
with tarfile.open(out,"w:gz",compresslevel=5) as tf:
    for p in [*files,e/"SHA256SUMS"]:
        tf.add(p,arcname=f"{e.name}/{p.relative_to(e).as_posix()}",recursive=False)
with tarfile.open(out,"r:gz") as tf:
    manifest=tf.extractfile(e.name+"/SHA256SUMS").read().decode("utf-8")
    expected={name:sha for sha,name in (line.split("  ",1) for line in manifest.splitlines())}
    count=0
    for x in tf:
        name=x.name.split("/",1)[1]
        if name in expected:
            actual=sha256(tf.extractfile(x).read()).hexdigest()
            if actual!=expected[name]:
                raise ValueError(f"Archive verification failed for {name}")
            count+=1
    assert count==len(expected)
out.with_suffix(out.suffix+".sha256").write_text(f"{sha256(out.read_bytes()).hexdigest()}  {out.name}\n")
print("Verified archived evidence files",count)
