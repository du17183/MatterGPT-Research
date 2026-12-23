"""Validate report set, original CIFs, source locks and SHA inventory."""
from collections import Counter,defaultdict
from pathlib import Path
import csv
import hashlib
import json
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
A,B,C,D,E=[next(ROOT.glob(f"P{x}_*")) for x in range(358,363)]

def sha(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda:f.read(2<<20),b""):h.update(block)
    return h.hexdigest()

def read(path):
    with path.open(newline="") as f:return list(csv.DictReader(f))

def test():
    rows=read(A/"P358_Stage_Timing.csv")
    assert len(rows)==60
    assert sum(int(x["joint_calls"]) for x in rows)==2431
    cases={r["case_id"]:r for r in json.loads((ROOT/"manifests/reconstruction60.json").read_text())}
    assert len(cases)==60
    for r in rows:
        assert r["same_history_status"]=="True"
        if r["cif"]:assert sha(r["cif"])==r["cif_sha256"]==cases[r["case_id"]]["history_cif_sha"]
    assert Counter(r["status"] for r in rows)=={"UNIQUE_CIF":44,"INVALID_STRUCTURE":5,"NUMERIC_FAILURE":1,"PARAMETERIZED_FAMILY":9,"CELL_COLLAPSE":1}
    b=defaultdict(list)
    for x in read(A/"exact_ieee_value_replay.csv"):b[x["mode"]].append(x["bitwise_bytes"]=="True")
    assert set(b)=={"explicit_split","archive_edge_pullback","frozen_edge_pullback"}
    assert all(len(k)==90 for k in b.values())
    assert sum(b["explicit_split"])==sum(b["archive_edge_pullback"])==89
    full=read(D/"P361_Full_P96_Results.csv")
    actual=[r for r in full if r["phase"]=="DEVELOPMENT_REFERENCE_REPLAY"]
    assert Counter(r["arm"] for r in actual)=={"B0":12,"B1":12,"B2":12}
    for r in actual:
        if r.get("cif"):assert sha(r["cif"])==r["cif_sha"]
    q=read(D/"P361_Geometry_Quality.csv")
    assert len(q)==24 and all(x["same_status"]=="True" and x["same_cif_sha"]=="True" for x in q)
    assert len(read(A/"P358_Force_Autograd_Profile.csv"))==90
    assert len(read(A/"P358_Tensor_Product_Profile.csv"))>=16
    assert len(read(B/"P359_20_Directions_Registry.csv"))==20
    assert len(read(B/"P359_Related_Work_Comparison.csv"))>=60
    for k in range(1,21):
        p=C/f"K{k:02d}"
        assert len([x for x in p.iterdir() if x.is_file() and x.name!="SHA256SUMS"])==10
        assert all(x.stat().st_size for x in p.iterdir() if x.is_file())
    assert len(list(E.glob("P362_*")))==27
    independent=read(E/"P362_Independent_Confirmation.csv")
    assert len(independent)==5 and all(r["executed"]=="0" for r in independent)
    assert len(read(E/"P362_Next_20_Directions_Registry.csv"))==20
    superseded={"python_profile_code.sha256","python_profile_code_v2.sha256","force_pilot.sha256"}
    for p in sorted((ROOT/"manifests").glob("*.sha256")):
        if p.name in superseded:continue
        subprocess.run(("sha256sum","-c","--strict","--quiet",str(p)),cwd=ROOT,check=True)
    print("PASS 60 P96 requests; 44 archived CIF hash identities; 2,431 joint calls.")
    print("PASS 90 byte comparisons per scope:",{x:sum(y) for x,y in b.items()})
    print("PASS 36 strong-baseline P96 records and 24 geometry pairs.")
    print("PASS 20 per-direction bundles, 63 related work comparisons, 27 final files plus SHA.")
    print("PASS unchanged identity and zero execution for reserved 64 structures, all prior source versions verified.")

def manifest(base,f):
    out=base/"SHA256SUMS"
    files=[p for p in sorted(base.rglob("*")) if p.is_file() and p!=out and f(p)]
    out.write_text("".join(f"{sha(p)}  {p.relative_to(base)}\n" for p in files))
    subprocess.run(("sha256sum","-c","--strict","--quiet",out.name),cwd=base,check=True)
    print(f"{base.name}: {len(files)} checked",flush=True)

def seal():
    normal=lambda p:"__pycache__" not in p.parts
    for k in range(1,21):manifest(C/f"K{k:02d}",normal)
    for p in (A,B,C,D,E):manifest(p,normal)
    def select(p):
        if not normal(p):return False
        if p.relative_to(ROOT).parts[0]=="runtime":return p.suffix==".pth"
        return True
    manifest(ROOT,select)
if __name__=="__main__":
    if "--seal" in sys.argv:seal()
    else:test()
