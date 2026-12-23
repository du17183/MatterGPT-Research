"""Deliverable and identity verification with no simulation or model calls."""
from collections import Counter
import csv,json
import subprocess
import sys
from pathlib import Path
from common353 import ROOT,A,B,C,D,E,CASE_DIR,csvread,hashfile,read,roster

def verify():
    assert len(roster())==60 and len({x["request"] for x in roster()})==60
    raw=csvread(A/"full_native_runtime.csv")
    assert len(raw)==60
    assert Counter(x["status"] for x in raw)=={"UNIQUE_CIF":44,"PARAMETERIZED_FAMILY":9,"INVALID_STRUCTURE":5,"NUMERIC_FAILURE":1,"CELL_COLLAPSE":1}
    source={x["case_id"]:x for x in roster()}
    for r in raw:
        if r["cif"]:
            assert r["cif_sha"]==hashfile(Path(r["cif"]))==source[r["case_id"]]["history_cif_sha"]
    assert len(csvread(B/"P354_Neighbor_List_Profile.csv"))==973
    assert len(csvread(B/"P354_Model_Inference_Profile.csv"))==90
    exact=csvread(B/"P354_Exact_ASE_Timing.csv")
    assert len(exact)==90 and all(r["bitwise"]=="True" for r in exact)
    stat=read(B/"exact_ase_timing_summary.json")
    assert abs(sum(stat["phase_fractions"].values())-1.)<1e-12
    gf=csvread(A/"native_lapack_profile.csv")
    assert len(gf)==5 and all(r["topology_same"]=="True" for r in gf)
    full=csvread(D/"full_p96_runtime.csv")
    assert len(full)==72 and Counter(x["campaign"] for x in full)=={"strong_baseline":48,"Q06":24}
    checks=[r for r in csvread(D/"full_p96_quality.csv") if r["id"]=="Q06"]
    assert len(checks)==12
    assert all(all(r[k]=="True" for k in ("same_status","same_cif_sha","same_x_end","same_nequip_last",
               "same_geometry_diagnostics","same_graph","from_same_x0","from_same_target","from_same_bound","force_calls_match","F_calls_match"))
               for r in checks)
    p=csvread(D/"q06_equal_cores_comparison.csv")
    assert len(p)==6 and all(r["topology_bitwise"]=="True" for r in p)
    ends=csvread(E/"P357_Independent_Confirmation.csv")
    assert len(ends)==4 and all(r["executed"]=="0" for r in ends)
    assert len(list(E.glob("P357_*")))==27
    dirs=[D/f"Q{i:02d}" for i in range(1,21)]
    assert all(len([x for x in d.iterdir() if x.is_file() and x.name!="SHA256SUMS"])==9 for d in dirs)
    assert len(csvread(E/"P357_20_Directions_Registry.csv"))==20
    assert len(csvread(E/"P357_Next_20_Directions_Registry.csv"))==20
    print("PASS 60 original runtime rows; 44 archived CIF byte identities recomputed.")
    print("PASS 973 graphs, 90 exact split model timings, 5/5 native telemetry topology identities.")
    print("PASS 48 strong-baseline runs + 24 Q06 runs; 12/12 matched statuses and endpoints; 6 equal-core workload pairs.")
    print("PASS 20 candidate folders, 27 final files before SHA, 64 held-out identity with zero execution.")
    for f in sorted((ROOT/"manifests").glob("*.sha256")):
        subprocess.run(["sha256sum","-c","--strict","--quiet",str(f)],cwd=ROOT,check=True)
    print("PASS each pre-run SHA lock and local profile assets.")

def write_manifest(base,local):
    lock=base/"SHA256SUMS"
    items=sorted(p for p in base.rglob("*") if p.is_file() and p!=lock and local(p))
    lock.write_text("".join(f"{hashfile(p)}  {p.relative_to(base)}\n" for p in items))
    subprocess.run(["sha256sum","-c","--strict","--quiet",lock.name],cwd=base,check=True)
    print(f"{base.name}: {len(items)} SHA256 entries verified.")

def seal():
    keep=lambda x:"__pycache__" not in x.parts
    for i in range(1,21):
        write_manifest(D/f"Q{i:02d}",keep)
    for path in (A,B,C,D,E):write_manifest(path,keep)
    def durable(p):
        if not keep(p):return False
        if p.relative_to(ROOT).parts[0]=="runtime":return p.suffix==".pth"
        return True
    write_manifest(ROOT,durable)
if __name__=="__main__":
    if "--seal" in sys.argv:seal()
    else:verify()
