"""Write manifests and archive research evidence without transient caches."""
from pathlib import Path
from hashlib import sha256
import sys
import tarfile

root,archive=map(Path,sys.argv[1:])
exclude={"cache","matplotlib","warp","__pycache__","scratch","nequip","p0-runtime","alignn-runtime"}

def usable(p):
    return not p.is_symlink() and p.is_file() and not exclude.intersection(p.relative_to(root).parts) and p.suffix not in (".pyc",)

def add_digest(root,paths):
    with (root/"SHA256SUMS").open("w") as f:
        for p in sorted(paths):
            f.write(f"{sha256(p.read_bytes()).hexdigest()}  {p.relative_to(root).as_posix()}\n")

for m in sorted((root/"methods").glob("N[0-9][0-9]")):
    add_digest(m,[p for p in m.rglob("*") if usable(p) and p.name!="SHA256SUMS"])
subset=[p for p in root.rglob("*") if usable(p) and p!=root/"SHA256SUMS"]
add_digest(root,subset)
archive.parent.mkdir(exist_ok=True)
with tarfile.open(archive,"w:gz",compresslevel=6) as f:
    for p in sorted([*subset, root/"SHA256SUMS"]):
        f.add(p,arcname=f"{root.name}/{p.relative_to(root).as_posix()}",recursive=False)
print(f"Packed {len(subset)+1} files")
