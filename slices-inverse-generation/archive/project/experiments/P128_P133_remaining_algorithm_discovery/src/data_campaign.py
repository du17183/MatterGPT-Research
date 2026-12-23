"""Freeze panels before native replay, separately bind B pairs and A references."""
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from time import perf_counter
import os

import numpy as np
from pymatgen.core import Structure

from common import HOME, P125, P127, FOLDS, QUOTAS, rng_key, digest, dump, read_csv, write_csv, append, journal
from common import certify, init_native, roster, Graph, pair, make_matcher, equivalent
from prep125 import symbols, reference_graph, transfer


def plan():
    bottom = read_csv(P125/"data/roster_audit.csv")
    p127 = read_csv(P127/"data/panel.tsv", delimiter="\t")
    exposed = {r["comp"] for r in bottom if r["status"]=="SELECTED"} | {r["comp"] for r in p127}
    ids = {r["e2"] for r in p127} | {r["e2"] for r in bottom if r["status"]=="SELECTED"}
    bins = defaultdict(list)
    for r in bottom:
        if r["status"]!="AVAILABLE" or r["comp"] in exposed or r["e2"] in ids:
            continue
        x = rng_key("P128.group.v1/"+r["comp"])%100
        fold = FOLDS[0 if x<63 else 1 if x<74 else 2 if x<87 else 3]
        bins[fold,r["bucket"]].append(r | {"fold":fold})
    chosen, reference = [], []
    for (f, b), vals in sorted(bins.items()):
        vals.sort(key=lambda r: rng_key("P128.panel.v1/"+r["e2"]))
        assert len(vals) >= QUOTAS[f]
        chosen.extend(vals[:QUOTAS[f]])
        if f == "train":
            tail = vals[QUOTAS[f]:]
            tail.sort(key=lambda r: rng_key("P128.selfsupervised.v1/"+r["e2"]))
            reference.extend(tail[:768])
    for f,name in [(f,"sealed_final" if f=="final" else f) for f in FOLDS]:
        write_csv(HOME/"data"/(name+"_panel.csv"), [r for r in chosen if r["fold"]==f])
    write_csv(HOME/"data/A_train_panel.csv", reference)
    with (HOME/"manifests/panels.sha256").open("x") as f:
        for p in sorted((HOME/"data").glob("*panel.csv")):
            f.write(digest(p.read_bytes())+"  "+str(p.relative_to(HOME))+"\n")
    for field in ("e2", "comp", "raw_sha", "cif_sha"):
        s = {f:{r[field] for r in chosen if r["fold"]==f} for f in FOLDS}
        s["train"] |= {r[field] for r in reference}
        assert not any(s[a]&s[b] for i,a in enumerate(FOLDS) for b in FOLDS[:i]), field
    return chosen, reference


def bind_reference(task):
    m,r = task
    try:
        q = Graph.from_edges(*r["graph"])
        x = Structure.from_str(r["cif"],fmt="cif",primitive=False)
        if len(x)!=len(q.symbols) or sorted(symbols(x))!=sorted(q.symbols):
            raise ValueError("node multiset mismatch")
        g = reference_graph(x)
        proof = equivalent(g,q,candidate_cap=20000,map_cap=3000)
        if proof.verdict != "EQUAL":
            raise ValueError("E2 "+proof.verdict)
        f,h = transfer(x.frac_coords,x.lattice.matrix,g,q,proof)
        if pair(x,Structure(h,q.symbols,f),make_matcher(False))!=(True,False):
            raise ValueError("registered CIF strict mismatch")
        ch = np.linalg.cholesky(h@h.T)
        if not np.isfinite(f).all() or not np.isfinite(ch).all():
            raise ValueError("nonfinite geometry")
        return (m | {"admission":"ADMITTED"}, dict(id=m["id"],e2=m["e2"],composition=m["comp"],symbols=q.symbols,
                    F0=f.tolist(),H0=ch.tolist(),Y=f.tolist(),HY=ch.tolist(),edges=q.edges,raw_edges=q.edges,
                    raw_sha=m["raw_sha"],cif_sha=m["cif_sha"]))
    except (ValueError, RuntimeError, ArithmeticError, TypeError, IndexError, np.linalg.LinAlgError) as e:
        return m | {"admission":"REJECTED","reason":repr(e)}, None


def main():
    start=perf_counter()
    panel, ax = plan()
    print("PANELS LOCKED", Counter(m["fold"] for m in panel), "A", len(ax), flush=True)
    full,_ = roster()
    by = {(r["id"],r["raw_sha"]):r for r in full}
    def tasks(choices):
        for m in choices:
            r = by[m["id"],m["raw_sha"]]
            assert r["label_sha"]==m["cif_sha"]
            yield m,r
    opt = os.environ.get("P128_DATA_BRANCH","B")
    if opt != "B":
        raise ValueError(opt)
    a_start = perf_counter()
    with ProcessPoolExecutor(max_workers=14) as pool, \
         (HOME/"data/A_admission.jsonl").open("x",buffering=1) as remarks, \
         (HOME/"data/A_train.jsonl").open("x",buffering=1) as result:
        a_count=Counter()
        for i,(rec,r) in enumerate(pool.map(bind_reference,tasks(ax),chunksize=4),1):
            append(remarks,rec)
            a_count[rec["admission"]]+=1
            if r: append(result,r)
            if i%512==0: print("A", i, dict(a_count), flush=True)
    dump(HOME/"data/A_summary.json",dict(admission=a_count,wall_s=perf_counter()-a_start))
    print("A complete",a_count,flush=True)
    t = perf_counter()
    b_count=Counter()
    prior=[r for r in journal(P125/"data/pairs.jsonl") if r["fold"] in {"train","calibration"}]
    with (HOME/"data/B_admission.jsonl").open("x",buffering=1) as records, \
         (HOME/"data/B_pairs.jsonl").open("x",buffering=1) as output, \
         ProcessPoolExecutor(max_workers=24,initializer=init_native) as pool:
        for r in prior:
            fold = r["fold"] if r["fold"]=="train" else "validation"
            b_count["reused_"+fold]+=1
            append(output,r | {"fold":fold})
        work = [m for m in panel if m["fold"]!="final"]
        for i,(rec,r) in enumerate(pool.map(certify,tasks(work),chunksize=2),1):
            append(records,rec)
            b_count[rec["fold"]+"_"+rec["admission"]]+=1
            if r: append(output,r)
            if i%128==0: print("B",i,dict(b_count),flush=True)
    b = journal(HOME/"data/B_pairs.jsonl")
    a = journal(HOME/"data/A_train.jsonl")
    folds = {f:[r for r in b if r["fold"]==f] for f in FOLDS[:3]}
    for field in ("e2","composition","raw_sha","cif_sha"):
        spec = {f:{r[field] for r in folds[f]} for f in FOLDS[:3]}
        spec["train"] |= {r[field] for r in a}
        fk = "comp" if field=="composition" else field
        spec["final"]={r[fk] for r in panel if r["fold"]=="final"}
        assert not any(spec[k]&spec[j] for i,k in enumerate(FOLDS) for j in FOLDS[:i]), field
    assert len(folds["discovery"])>=192 and len(folds["validation"])>=128 and len(folds["train"])>=1000
    dump(HOME/"data/B_summary.json",dict(admission=b_count,counts={f:len(v) for f,v in folds.items()},
             total_wall_s=perf_counter()-start,native_wall_s=perf_counter()-t,final_unopened=sum(x["fold"]=="final" for x in panel)))
    print("DATA COMPLETE",b_count,flush=True)


if __name__=="__main__":
    main()
