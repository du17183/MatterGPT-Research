"""Cross-check exact solvers and extraction of native representatives."""
from collections import Counter
from itertools import combinations
from time import perf_counter_ns
import csv
import gzip
import hashlib
import json
import random
import tracemalloc
import numpy as np

from codec184 import ROOT, OLD, edges, expanded, signed, switch, read_rows, write_csv, dump
from gfs184 import DBM, OrdinaryIncremental, bellman, bounded_enumeration, smt_witness, verify_cycle

P = ROOT / "P181_gauge_difference_constraints"


def check_witness(graph, witness):
    return witness is not None and all(max(map(abs,t))<=1 for _,_,t in switch(graph,witness))


def native_packet(n, g, w, atoms, header, key, attempts=16):
    from gain179 import C2, as_words, c2
    from repair_chart179 import alternate
    terms = []
    rng = random.Random(int(hashlib.sha256(key.encode()).hexdigest()[:16],16))
    current = w
    if current is None:
        return None, terms
    for i in range(attempts+1):
        bounded = switch(g,current)
        assert check_witness(g,current)
        words = as_words(header,atoms,bounded)
        raw = " ".join(words)
        try:
            c2_valid = c2(words)
            native = C2.native(raw)
        except (ValueError,IndexError,KeyError,AssertionError) as e:
            c2_valid,native=False,False
            error = f"{type(e).__name__}: {e}"
        else:
            error = ""
        terms.append(dict(attempt=i,c2=c2_valid,native=native,error=error,representative=raw))
        if c2_valid and native:
            return raw, terms
        if i < attempts:
            current = alternate(n,g,current,rng)
    return None, terms


def main():
    from gain179 import as_words, c2, C2, chart
    from periodic166 import parse
    from core179 import checked, prior
    history = OLD / "P176_discrete_diffusion_and_projection/P176_Bounded_Chart_Projection.csv"
    prior_rows = list(csv.DictReader(history.open()))
    by_id = {r["id"]:r for r in read_rows() if r["split"]=="Validation"}
    p124 = {}
    with gzip.open(checked(prior(124),"data/gauge_records.jsonl.gz"), "rt") as f:
        for item in map(json.loads,f):
            hdr,atom,rs,_ = parse(item["raw"])
            p124[item["id"]] = dict(header=hdr, atoms=atom, graph=signed(rs))
    cases = []
    for r in prior_rows:
        key = r["id"]
        source = p124[key] if r["cohort"]=="P124_48" else by_id[key]
        raw = source["graph"] if r["cohort"]=="P124_48" else edges(source)
        n = len(source["atoms"])
        wide,_ = expanded(n,raw)
        cases.append((key,r["cohort"],n,wide,True,source,raw))
    text = json.loads((OLD / "data/reverse_boundary.json").read_text())["source"]
    _,atoms,graph,_ = parse(text)
    fixture = signed(graph)
    wide, _ = expanded(len(atoms),fixture)
    assert (0,1,(2,0,0)) in wide and (0,1,(0,0,0)) in wide
    cases.append(("p179_witness","counterexample",len(atoms),wide,True,None,None))
    named = [
        ("rank0",1,(),True),
        ("rank1",1,((0,0,(1,0,0)),),True),
        ("rank2",1,((0,0,(1,0,0)),(0,0,(0,-1,0))),True),
        ("rank3",1,((0,0,(1,0,0)),(0,0,(0,-1,0)),(0,0,(0,0,1))),True),
        ("self_oob",1,((0,0,(2,0,0)),),False),
        ("gapped_parallel",2,((0,1,(-1,0,0)),(0,1,(2,0,0))),False),
        ("disconnected",3,((0,0,(0,0,1)),(1,2,(3,2,0))),True),
        ("mixed_mask",3,((0,1,(0,0,0)),),True),
        ("inconsistent_triangle",3,((0,1,(2,0,0)),(1,2,(2,0,0)),(0,2,(-2,0,0))),False),
    ]
    for key,n,g,truth in named:
        cases.append((key,"fixture",n,g,truth,None,None))
    rnd = random.Random(181184)
    for i in range(128):
        n=rnd.randint(1,3)
        pair=[(u,v) for u in range(n) for v in range(u,n)]
        label_range=1 if i<64 else 4
        rows = tuple(sorted({(*rnd.choice(pair),tuple(rnd.randint(-label_range,label_range) for _ in range(3))) for j in range(rnd.randint(1,9))}))
        if i<64:
            rows=switch(rows,[tuple(rnd.randint(-3,3) for _ in range(3)) for _ in range(n)])
        cases.append((f"synth_{i:03}","synthetic",n,rows,True if i<64 else None,None,None))

    checked_rows, inc, certs, reps = [], [], [], []
    durations = {key:[] for key in ("S4_Full","S5_generic","S5_event","S3_SMT","S2_Enum","S4_prefix","S5_event_prefix","S5_generic_prefix")}
    for j,(key,cohort,n,g,truth,src,raw) in enumerate(cases):
        started=perf_counter_ns()
        w,neg,scan=bellman(n,g)
        bf_ns=perf_counter_ns()-started
        assert check_witness(g,w) or (w is None and verify_cycle(g,neg))
        if neg is not None:
            certs.append(dict(id=key,graph=g,**neg))
        started=perf_counter_ns()
        solver=smt_witness(n,g)
        smt_ns=perf_counter_ns()-started
        assert (w is None)==(solver is None)
        assert solver is None or check_witness(g,solver)
        enum = None
        if n<=3:
            p0=perf_counter_ns()
            enum=bounded_enumeration(n,g)
            durations["S2_Enum"].append(perf_counter_ns()-p0)
            assert (enum is None)==(w is None)
            assert enum is None or check_witness(g,enum)
        if truth is not None:
            assert (w is not None)==truth
        legacy_match = (chart(n,g)[0] is None)==(w is None)
        assert legacy_match
        checked_rows.append(dict(id=key,cohort=cohort,n=n,edges=len(g),raw_check=all(max(map(abs,t))<=1 for _,_,t in g),
                                 old_bellman_agrees=legacy_match,feasible=w is not None,smt_feasible=solver is not None,
                                 enumeration=(enum is not None) if n<=3 else "NOT_APPLICABLE",
                                 certificate_valid=neg is None or verify_cycle(g,neg),witness_valid=w is None or check_witness(g,w),
                                 bellman_ns=bf_ns,smt_ns=smt_ns,relax_scans=scan))
        dbm,gen = DBM(n),OrdinaryIncremental(n)
        prefix=[]
        ns = [0,0,0]
        for row in g:
            p0=perf_counter_ns()
            wf,negative,_=bellman(n,(*prefix,row))
            ts=[perf_counter_ns()-p0]
            p0=perf_counter_ns()
            generic=gen.add(row)
            ts.append(perf_counter_ns()-p0)
            p0=perf_counter_ns()
            fast=dbm.add(row)
            ts.append(perf_counter_ns()-p0)
            for k,label in enumerate(("S4_prefix","S5_generic_prefix","S5_event_prefix")):
                durations[label].append(ts[k])
                ns[k] += ts[k]
            inc.append(dict(id=key,event=len(prefix)+1,u=row[0],v=row[1],gain=row[2],feasible=fast,
                            full_ns=ts[0],generic_ns=ts[1],event_ns=ts[2]))
            assert fast==generic==(wf is not None)
            assert np.array_equal(dbm.d,gen.state.d)
            if not fast:
                assert verify_cycle((*prefix,row),negative)
                break
            prefix.append(row)
            assert check_witness(prefix,dbm.witness())
        for label,value in zip(("S4_Full","S3_SMT","S5_generic","S5_event"),(bf_ns,smt_ns,ns[1],ns[2]),strict=True):
            durations[label].append(value)
        if src is not None:
            orig = C2.native(" ".join(as_words(src["header"],src["atoms"],raw)))
            out, trail = native_packet(n,g,w,src["atoms"],src["header"],key)
            assert all(switch(g,w)[i][0:2]==g[i][0:2] for i in range(len(g)))
            old_failed = prior_rows[j]["original_native"]=="True" and prior_rows[j]["projected_native"]=="False"
            reps.append(dict(id=key,cohort=cohort,old_default_rejected=old_failed,original_native=orig,
                             default_native=trail[0]["native"],alternative_success=bool(out),attempts=len(trail),
                             pure_gauge=True,output=out or "",all_attempts=json.dumps(trail,ensure_ascii=False)))
        if j % 100 == 0:
            print("audited",j,flush=True)
    recovered=[r for r in reps if r["old_default_rejected"]]
    assert len(recovered)==6 and all(r["alternative_success"] for r in recovered)
    summary=[]
    for label, ns in durations.items():
        q=np.quantile(ns,[.5,.95,.99])/1e6
        summary.append(dict(solver=label,calls=len(ns),p50_ms=q[0],p95_ms=q[1],p99_ms=q[2],total_ms=sum(ns)/1e6))
    tracemalloc.start()
    structure=DBM(20)
    _, extra = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    dump(P / "solver_memory.json", dict(n=20,dbm_buffer_bytes=structure.d.nbytes,tracemalloc_creation_peak_bytes=extra,
         smt_per_call_native_heap="NOT_MEASURED"))
    write_csv(P / "P181_Exact_Solver_Comparison.csv",checked_rows)
    write_csv(P / "P181_Incremental_Solver_Results.csv",inc)
    write_csv(P / "P181_Runtime_Comparison.csv",summary)
    write_csv(P / "P181_Six_Rejected_Graphs_Recovery.csv",recovered)
    write_csv(ROOT / "P184_Gauge_Projection_Comparison.csv",reps)
    dump(P / "P181_Negative_Cycle_Certificates.json",certs)
    dump(ROOT / "data" / "solver_audit.json",dict(cases=len(checked_rows),prefix=len(inc),certs=len(certs),
         feasible=sum(r["feasible"] for r in checked_rows),enum=sum(r["enumeration"]!="NOT_APPLICABLE" for r in checked_rows),
         recovered=len(recovered),native_total=sum(r["alternative_success"] for r in reps),runtime=summary))


if __name__=="__main__":
    main()
