"""Create and verify release SHA256 lists without touching external or temporary data."""
from common import R,E,D,A,B,C,sh
def write(base,root=False):
    path=base/"SHA256SUMS"
    assert not path.exists()
    data=[]
    for p in sorted(base.rglob("*")):
        if p==path or not p.is_file():continue
        q=p.relative_to(base)
        if "__pycache__" in q.parts or p.suffix in {".lock",".pending"}:continue
        if root and q.parts[0]=="runtime" and p.suffix!=".pth":continue
        data.append((sh(p),q.as_posix()))
    with path.open("x") as f:
        for h,name in data:f.write(f"{h}  {name}\n")
    print(path.relative_to(R),len(data))
if __name__=="__main__":
    for p in (A,B,C,D,E):write(p)
    write(R,True)
