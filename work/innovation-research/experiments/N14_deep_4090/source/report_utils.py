"""Read and publish stable-format research receipts."""
from pathlib import Path
import csv
import json
import sys

lab=Path(sys.argv[1])

def read(name):
    p=lab/name
    if not p.is_file():
        return []
    with p.open() as h:
        return list(csv.DictReader(h))
def js(name):
    p=lab/name
    return json.loads(p.read_text()) if p.exists() else {}
def save(name,string):
    (lab/name).write_text(string.strip()+"\n")
def put(name,rows):
    assert rows
    with (lab/name).open("w") as h:
        w=csv.DictWriter(h,list(rows[0]))
        w.writeheader()
        w.writerows(rows)
def time(p):
    try:
        w,u,s,c=p.read_text().splitlines()[-1].split(",")
        return float(w),float(u)+float(s),int(c)
    except (FileNotFoundError,IndexError,ValueError):
        return None
def pct(v):
    return "—" if v is None or v=="" else f"{float(v):+.2%}"
def ci(r):
    return f"[{pct(r.get('ci_low'))}, {pct(r.get('ci_high'))}]" if r else "—"
def effect(r):
    return pct(r.get("effect")) if r else "—"
def sel(rows,a,c):
    return next((r for r in rows if r["arm"]==a and r["control"]==c),{})
def val(r,k,default="—"):
    return r.get(k,default)
def md(headers,rows):
    return "\n".join(["| "+" | ".join(headers)+" |","| "+" | ".join("---" for _ in headers)+" |",
                      *["| "+" | ".join(str(v).replace("|","／") for v in r)+" |" for r in rows]])
