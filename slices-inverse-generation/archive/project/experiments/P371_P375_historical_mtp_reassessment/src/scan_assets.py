"""Inventory archived regular files and directories, without opening protected cohorts."""
import csv
import hashlib
import json
import os
import re
import stat
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo

R = Path(__file__).resolve().parents[1]
PROJ = R.parents[1]
DXL = PROJ.parent
TEXT = {".md",".csv",".tsv",".json",".jsonl",".yaml",".yml",".py",".sh",".txt",".log",".sha256",
        ".toml",".cc",".c",".cpp",".cu",".hpp",".R",".jl",".cfg",".ini",".tex",".ipynb",".out",".err"}
CK = {".pt",".pth",".ckpt",".safetensors",".bin",".h5"}
DATA = {".cif",".npz",".npy",".parquet",".pkl",".pickle",".zip",".gz",".xz",".sdf",".vasp"}
COLS = ("root","path","kind","bytes","mtime_cst","coverage","read_bytes","sha256","note")
D_COLS = ("root","path","phase_codes","mtime_cst","scope")

def rows(path, headers, items):
    with path.open("w",newline="",encoding="utf8") as f:
        w=csv.DictWriter(f,headers);w.writeheader();w.writerows(items)

def local(p):
    return str(p.relative_to(DXL))

def stamp(t):
    return datetime.fromtimestamp(t,ZoneInfo("Asia/Shanghai")).isoformat(timespec="seconds")

def protects(p):
    rel=local(p)
    if re.search(r"(?:p146[^/]*(?:final|sealed|lockbox)|final[_-]?160)",rel,re.I):
        return True
    return "/P146_" in rel and re.search(r"(^|/)[^/]*(final|holdout|sealed|lockbox|protected)[^/]*(/|$)",rel,re.I)

def kind(p):
    suffix=p.suffix.lower()
    if suffix in CK:return "checkpoint"
    if suffix in DATA:return "structure" if suffix in (".cif",".vasp",".sdf") else "data_binary"
    if suffix in TEXT or "sha256" in p.name.lower() or p.name.lower().startswith("readme"):
        if suffix in {".py",".c",".cc",".cpp",".sh",".hpp",".cu"}:return "source"
        if suffix in {".csv",".tsv",".json",".jsonl",".yaml",".yml"}:return "structured_text"
        return "text"
    return "other"

def root_specs():
    ex = PROJ/"experiments"
    for d in sorted(ex.iterdir()):
        if d.is_dir() and d != R:
            yield d,"project_experiment"
    for name in ("p15_20261122","reports","data","configs","checkpoints","scripts","repositories","environment","logs","runtime"):
        d=PROJ/name
        if d.is_dir():
            yield d,"project_support"
    for d in sorted((DXL/"experiments").iterdir()):
        if d.is_dir() and re.search(r"pgcd|mattergpt|mattersim|sli2cry",d.name,re.I):
            yield d,"external_historical"
    d=DXL/"slices_baseline_diagnostic_20261120"
    if d.is_dir():yield d,"external_baseline"
    for d in sorted(DXL.iterdir()):
        if d.is_dir() and re.search(r"kernel|compiler|P26[1-7]",d.name,re.I):
            yield d,"external_kernel_candidate"

def scan(spec, output_dir=None, bounded_generated=False):
    root,scope=spec
    output_dir = output_dir or R/"evidence/inventory"
    rec, dirs, errors=[], [], []
    partitions=Counter()
    def error(ex):
        errors.append(dict(root=root.name,path=local(Path(ex.filename)),kind="directory",coverage="unreadable",note=str(ex)))
    for base, directories, files in os.walk(root,onerror=error,followlinks=False):
        bp=Path(base)
        phases="|".join(re.findall(r"(?:^|[/_-])P(\d+)",local(bp),re.I))
        try: ts=stamp(bp.stat().st_mtime)
        except OSError: ts=""
        dirs.append(dict(root=root.name,path=local(bp),phase_codes=phases,mtime_cst=ts,scope=scope))
        for x in list(directories):
            pp=bp/x
            if protects(pp) or x in {".git","__pycache__","site-packages",".venv",".conda","node_modules"} or pp.is_symlink():
                directories.remove(x)
                rec.append(dict(root=root.name,path=local(pp),kind="directory",
                                coverage="sealed" if protects(pp) else "opaque_dependency_or_link",note="subtree excluded from file denominator"))
        for name in files:
            p=bp/name
            t=kind(p)
            row=dict(root=root.name,path=local(p),kind=t,coverage="metadata",read_bytes=0)
            try:
                rel = p.relative_to(root).parts
                hot = (
                    len(rel) > 3
                    and not set(rel) & {"reports", "manifests", "config", "configs", "src", "sources"}
                    and (
                        re.fullmatch(r"\d{3,}[^/]*", p.stem)
                        or re.search(r"(?:^|_)sample[-_]?\d|^request[-_]?\d|^[0-9a-f]{24,}$", p.stem, re.I)
                        or any(re.fullmatch(r"[0-9a-f]{24,}", segment) for segment in rel[:-1])
                        or p.name in {"guarded_result.json", "delivery.json"}
                    )
                )
                if bounded_generated and hot and not protects(p) and (
                    t in {"text","structured_text"} or t == "structure" and partitions["structures"] >= 12
                ):
                    row.update(coverage="path_only",note="generated leaf: path enumerated; payload and stat deferred")
                    rec.append(row)
                    continue
                s=p.lstat()
                row.update(bytes=s.st_size,mtime_cst=stamp(s.st_mtime))
                if protects(p):
                    row.update(coverage="sealed",note="protected; unopened")
                elif stat.S_ISLNK(s.st_mode):
                    row.update(coverage="symlink_metadata",note=os.readlink(p))
                elif stat.S_ISREG(s.st_mode):
                    n=0
                    if t in {"text","source","structured_text"}:
                        n=s.st_size if s.st_size<=512_000 else min(s.st_size,65_536)
                    elif t=="structure" and partitions["structures"]<12:
                        partitions["structures"]+=1
                        n=min(s.st_size,262_144)
                    if n or s.st_size==0 and t in {"text","source","structured_text"}:
                        with p.open("rb") as f:
                            b=f.read(n)
                        complete=len(b)==s.st_size
                        row.update(read_bytes=len(b),coverage="full" if complete else "preview",
                                   sha256=hashlib.sha256(b).hexdigest())
                        if t=="structure":
                            row["note"]="CIF header and bytes checked; geometry not reassessed"
                else:row.update(coverage="nonregular")
            except OSError as ex:
                row.update(coverage="unreadable",note=str(ex))
            rec.append(row)
    rec.extend(errors)
    key = local(root).replace("/", "__") if root.name == "logs" else root.name
    fname=re.sub(r"[^A-Za-z0-9_.-]+","_",key)
    rows(output_dir/(fname+".csv"),COLS,rec)
    rows(output_dir/(fname+".dirs.csv"),D_COLS,dirs)
    return (local(root),scope,len(dirs),Counter(x["coverage"] for x in rec),Counter(x["kind"] for x in rec))

def main():
    (R/"evidence/inventory").mkdir(exist_ok=True)
    out=[]
    with ThreadPoolExecutor(max_workers=12) as pool:
        for result in pool.map(scan,root_specs()):
            out.append(result)
            print(result[0],result[2],sum(result[3].values()),flush=True)
    (R/"evidence/scan_summary.json").write_text(json.dumps(out,indent=2,ensure_ascii=False))
    merge()

def merge():
    base=R/"evidence/inventory"
    paths=sorted(p for p in base.glob("*.csv") if not p.name.endswith(".dirs.csv"))
    with (R/"P371_File_Audit_Manifest.csv").open("w",newline="",encoding="utf8") as wf:
        w=csv.writer(wf);w.writerow(COLS)
        for p in paths:
            with p.open(newline="",encoding="utf8") as f:
                z=csv.reader(f);next(z);w.writerows(z)
if __name__=="__main__":main()
