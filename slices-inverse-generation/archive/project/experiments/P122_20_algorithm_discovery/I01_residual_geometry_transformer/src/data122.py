"""Frozen-source replay and exact graph-chart label registration."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import sys
import time
import warnings

import numpy as np
from pymatgen.core import Structure

ROOT = Path(__file__).resolve().parents[1]
EXPERIMENTS = ROOT.parents[1]
DXL = EXPERIMENTS.parents[1]
P120 = EXPERIMENTS / "P120_periodic_geometry_feasibility"
sys.path.insert(0, str(EXPERIMENTS / "P121_periodic_geometry_pilots/src"))
from common121 import composition, equivalent, fold, Graph, jsonlines, parse, save, wrap
from common121 import emit
from f_alignment121 import translation_residual
from structure121 import extract as reference_graph, make_matcher, pair, transfer

AMFR = DXL / "experiments/20261120_compute-1_pgcd_amfr_p0/amfr/profiling"
SIX = DXL / "experiments/20261121_compute-1_sli2cry_p6"
SOURCES = [AMFR / n for n in ("cohort.jsonl", "full_stage12.jsonl", "full_det_stage3.jsonl")]
SOURCES += [SIX / "profiling/solver_inputs.jsonl.gz"]

def json_sha(data):
    return hashlib.sha256(json.dumps(data,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()

def source_sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024*1024), b""):
            h.update(chunk)
    return h.hexdigest()

def audit_p120():
    import csv
    a = json.loads((P120/"data/census.json").read_text())
    def load(path):
        with (P120/"data"/path).open() as f:
            return list(csv.DictReader(f))
    roster = load("roster.csv")
    pairs = load("e2_geometry_pairs.csv")
    various = {x["e2"] for x in pairs if x["kind"] == "SHAPE_OR_SITES" and x["same_header"] == "True"}
    membership = {x["e2"]:x["fold"] for x in roster}
    numbers = (len(roster), len(various), sum(membership[x] == "test" for x in various))
    if numbers != (a["rows"],a["shape_sites_same_header_groups"],a["shape_sites_same_header_test_groups"]):
        raise RuntimeError("P120 census fields do not agree with raw artifacts")
    return dict(bound_label_rows=numbers[0],same_input_multigeometry=numbers[1],test_multigeometry=numbers[2])

def symbols(x):
    return tuple(s.specie.symbol for s in x)

def clean_cell(x):
    a = x.lattice.matrix
    return np.linalg.cholesky(a @ a.T)

def registered_label(ref, fixed, q):
    if len(ref) != len(q.symbols) or Counter(symbols(ref)) != Counter(q.symbols):
        return None, "REFERENCE_NOT_SAME_NODE_MULTISET"
    actual = reference_graph(ref)
    proof = equivalent(actual,q,candidate_cap=20000,map_cap=3000)
    if proof.verdict != "EQUAL":
        return None, "GRAPH_" + proof.verdict
    f, h = transfer(ref.frac_coords,ref.lattice.matrix,actual,q,proof)
    ref_registered = Structure(h,q.symbols,f)
    ok, asymmetric = pair(ref,ref_registered,make_matcher(False))
    if not ok or asymmetric:
        raise ValueError("source geometry certificate failed after graph chart transfer")
    residual = translation_residual(f-fixed.frac_coords)
    cell = np.linalg.cholesky(h@h.T)
    return (fixed.frac_coords + residual, cell, list(proof.node_map)), "ADMITTED"

def unit(task):
    m,b,j = task
    ident = m["id"]
    q = parse(m["SLICES"])
    group = composition(q)
    row = dict(id=ident,fold=fold(group),composition=group,n=len(q.symbols),legacy_split=m["split"],
        raw_sha=hashlib.sha256(m["SLICES"].encode()).hexdigest(),cif_sha=hashlib.sha256(m["ref_cif"].encode()).hexdigest(),
        raw_cpu_s=b["wall_seconds"])
    if b["status"]!="HANDOFF":
        return row|dict(status="NO_STAGE1",error=b.get("exception")),None
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            ref=Structure.from_str(m["ref_cif"],fmt="cif",primitive=False)
            ref_archive=Structure.from_dict(b["ref"])
            first=Structure.from_dict(b["stage1"])
            second=Structure.from_dict(b["stage2"])
            if len(ref)!=len(ref_archive) or json_sha(ref.as_dict())!=json_sha(ref_archive.as_dict()):
                raise ValueError("archive reference dictionary differs from direct reparse")
            if symbols(first)!=q.symbols or symbols(second)!=q.symbols:
                raise ValueError("native initializer/Stage 2 ordering is inconsistent with SLICES")
            y,status = registered_label(ref,first,q)
            if y is None:
                return row|dict(status=status),None
            f,h,p=y
            if not np.isfinite(f).all() or not np.isfinite(h).all():
                raise ValueError("reference has non-finite values")
            old=j["arms"].get("B0") or {}
            mdata=dict(id=ident,fold=row["fold"],composition=group,
                symbols=q.symbols,edges=q.edges,F0=first.frac_coords.tolist(),H0=clean_cell(first).tolist(),
                F1=second.frac_coords.tolist(),H1=clean_cell(second).tolist(),Y=f.tolist(),HY=h.tolist(),
                label_index_into_query=p,stage1_s=b["timings"]["stage1_seconds"],
                stage12_s=b["timings"].get("stage12_seconds",b["wall_seconds"]),
                old_B0={k:old.get(k) for k in ("qualified","match","max_force","energy_eV_atom","routing_compute_seconds","converged")},
                raw_sha=row["raw_sha"],cif_sha=row["cif_sha"],native_dict_sha=json_sha(b["stage1"]))
            return row|dict(status=status),mdata
    except (KeyError,TypeError,ValueError,RuntimeError,IndexError,ArithmeticError,np.linalg.LinAlgError) as err:
        return row|dict(status="FAILED_REGISTRATION",error=repr(err)),None

def main():
    start=time.perf_counter()
    census=audit_p120()
    a,b,c=map(jsonlines,SOURCES[:3])
    by_ref={x["id"]:x for x in b};by_endpoint={x["id"]:x for x in c}
    assert len(a)==len(by_ref)==len(b)==len(c)==len(by_endpoint)==500
    ids={r["id"] for r in a}
    assert set(by_ref)==ids==set(by_endpoint)
    ledger=[];pairs=[]
    with ProcessPoolExecutor(max_workers=int(os.environ.get("P122_WORKERS","8"))) as executor:
        tasks=((x,by_ref[x["id"]],by_endpoint[x["id"]]) for x in a)
        for row,pair_ in executor.map(unit,tasks,chunksize=3):
            ledger.append(row)
            if pair_ is not None:pairs.append(pair_)
    emit(ROOT/"data/admission.csv",ledger)
    out=ROOT/"data/aligned.jsonl"
    with out.open("x") as f:
        for r in pairs:f.write(json.dumps(r,separators=(",",":"),allow_nan=False)+"\n")
    splits={name:{r["composition"] for r in pairs if r["fold"]==name} for name in ("train","calibration","test")}
    cross=sum(len(splits[k]&splits[j]) for j in splits for k in splits if j<k)
    if cross or len({q["id"] for q in pairs})!=len(pairs):
        raise RuntimeError("cross-fold composition or repeated ID")
    counts=Counter(q["fold"] for q in pairs)
    result=dict(full_requests=len(a),P120_recomputed=census,status=dict(Counter(r["status"] for r in ledger)),
        folds=dict(counts),fold_groups={k:len(v) for k,v in splits.items()},composition_overlap=cross,
        sources={str(p):source_sha(p) for p in SOURCES},aligned_sha=source_sha(out),
        wall_s=time.perf_counter()-start,GPU_h=0,
        evaluable=all(counts[v]>=t for v,t in [("train",80),("calibration",20),("test",30)]))
    save(ROOT/"data/admission_summary.json",result)
    print(json.dumps(result,ensure_ascii=False),flush=True)
if __name__=="__main__":
    main()
