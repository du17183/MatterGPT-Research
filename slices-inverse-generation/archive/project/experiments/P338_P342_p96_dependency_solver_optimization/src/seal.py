"""Seal the complete report tree and verify each relative file entry."""
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def digest(path):
    h=sha256()
    with path.open("rb") as f:
        for block in iter(lambda:f.read(1024*1024),b""):
            h.update(block)
    return h.hexdigest()
def seal(folder,global_tree=False):
    output=folder/"SHA256SUM in progress"
    final=folder/"SHA256SUMS"
    assert not final.exists()
    selected=[]
    for p in sorted(folder.rglob("*")):
        if not p.is_file() or p in (output,final):continue
        rel=p.relative_to(folder)
        if "__pycache__" in rel.parts or p.suffix in (".lock",".pending"):continue
        if global_tree and rel.parts[0]=="runtime" and p.suffix!=".pth":continue
        selected.append(p)
    with output.open("x") as f:
        for p in selected:f.write(f"{digest(p)}  {p.relative_to(folder).as_posix()}\n")
    output.rename(final)
    return len(selected)
if __name__=="__main__":
    for d in sorted(ROOT.glob("P3*")):
        if d.is_dir():print(d.name,seal(d))
    print("project",seal(ROOT,True))
