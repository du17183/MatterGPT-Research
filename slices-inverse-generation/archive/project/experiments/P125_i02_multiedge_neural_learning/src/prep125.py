"""Bind fresh source-labelled native Stage 1/2 pairs before fitting."""
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import redirect_stdout, redirect_stderr
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import signal
import sys
import tempfile
from time import perf_counter

import numpy as np
from pymatgen.core import Structure

ROOT = Path(__file__).resolve().parents[1]
EXP = ROOT.parent
P120 = EXP / "P120_periodic_geometry_feasibility"
P123 = EXP / "P123_periodic_multi_edge_audit"
P124 = EXP / "P124_gauge_consistent_multi_edge_geometry"
I01 = EXP / "P122_20_algorithm_discovery/I01_residual_geometry_transformer"
for path in [P120 / "src", P124 / "src", P123 / "src", I01 / "src"]:
    sys.path.insert(0, str(path))
from common124 import AMFR, Graph, composition, equivalent, journal, geom, reference_chart, split_edges
from data122 import clean_cell, make_matcher, pair, reference_graph, symbols, transfer, translation_residual
from gauge124 import tree_build, tree_potential, tree_raw_saved
from geometry_data120 import parse, roster
from geometry import GeometryObjective

DATA = ROOT / "data"
FOLDS = ("train", "calibration", "test", "reserve")
QUOTAS = dict(zip(FOLDS, (64, 24, 48, 32), strict=True))


def digest(x):
    return hashlib.sha256(x.encode() if isinstance(x, str) else x).hexdigest()


def save(name, obj):
    with (DATA / name).open("x") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2, allow_nan=False)
        f.write("\n")


def emit(name, table):
    table = list(table)
    keys = sorted({k for row in table for k in row})
    with (DATA / name).open("x", newline="") as f:
        writer = csv.DictWriter(f, keys)
        writer.writeheader()
        writer.writerows(table)


def append(f, row):
    f.write(json.dumps(row, separators=(",", ":"), ensure_ascii=False, allow_nan=False) + "\n")


def bind_panel():
    old = journal(AMFR / "cohort.jsonl")
    old_rows = journal(I01 / "data/aligned.jsonl")
    gauges = json.loads((P123 / "data/native_tree_gauges.json").read_text())
    old_cifs = {r["id"]: r for r in old}
    exposed = {composition(parse(r["SLICES"])) for r in old}
    exposed.update(r["composition"] for r in journal(P120 / "data/aligned_v4.jsonl.gz"))
    historical = [rebind(r, gauges, old_cifs) for r in old_rows if r["fold"] != "test"]
    refs, _ = roster()
    with (P120 / "data/roster.csv").open() as f:
        census = {(r["id"], r["raw_sha"]): r for r in csv.DictReader(f)}
    assert len(refs) == len(census) == 25225
    ledger = []
    reps = {}
    for row in refs:
        h = digest(row["cif"]) if row["cif"] else None
        c = census[row["id"], row["raw_sha"]]
        assert digest(row["raw"]) == c["raw_sha"] and (h or "") == c["label_sha"]
        assert row["comp"] == c["comp"]
        n = len(row["graph"][0])
        bucket = min(3, (n - 1) // 4)
        index = int(digest("P125.v1.fold|" + row["comp"])[:8], 16) % 100
        fold = FOLDS[0 if index < 44 else 1 if index < 61 else 2 if index < 84 else 3]
        meta = dict(id=row["id"], comp=row["comp"], e2=c["e2"], n=n, bucket=bucket,
                    raw_sha=c["raw_sha"], cif_sha=h, fold=fold, status="AVAILABLE")
        ledger.append(meta)
        if row["comp"] in exposed or row["bound_v4_aligned"]:
            meta["status"] = "HISTORICAL_EXCLUSION"
        elif not row["cif"] or not c["e2"] or n > 20:
            meta["status"] = "UNAVAILABLE"
        else:
            rank = digest("P125.v1.source|" + row["id"] + "|" + row["raw_sha"])
            key = c["e2"]
            prev = reps.get(key)
            if prev is None or rank < prev[0]:
                if prev:
                    prev[1]["status"] = "E2_NONREPRESENTATIVE"
                reps[key] = (rank, meta, row)
            else:
                meta["status"] = "E2_NONREPRESENTATIVE"
    by_bin = defaultdict(list)
    for _, m, r in reps.values():
        by_bin[m["fold"], m["bucket"]].append((m, r))
    chosen = []
    for (fold, bucket), options in sorted(by_bin.items()):
        options.sort(key=lambda x: digest("P125.v1.panel|" + x[0]["e2"]))
        for m, r in options[:QUOTAS[fold]]:
            m["status"] = "SELECTED"
            chosen.append((m, r))
    assert Counter(m["fold"] for m, _ in chosen) == {k: 4 * v for k, v in QUOTAS.items()}
    emit("roster_audit.csv", ledger)
    emit("panel_plan.csv", (m for m, _ in chosen))
    plan = DATA / "panel_plan.csv"
    (ROOT / "manifests/panel.sha256").write_text(digest(plan.read_bytes()) + "  data/panel_plan.csv\n")
    print("PANEL FROZEN", Counter(m["fold"] for m, _ in chosen), Counter(r["status"] for r in ledger), flush=True)
    return chosen, historical


def rebind(row, gauges, old):
    r = old[row["id"]]
    graph = Graph.from_edges(row["symbols"], row["edges"])
    ref, h, _ = reference_chart(r, row, graph)
    k = np.array(gauges[row["id"]], dtype=int)
    e, t = split_edges(graph.edges)
    return bound(row | dict(e2="P122:" + row["id"], origin="P122"), graph, e, t, k, ref, h)


def bound(row, graph, e, t, k, fref, href):
    f0 = np.asarray(row["F0"])
    target = fref + k
    te = t + k[e[:, 0]] - k[e[:, 1]]
    np.testing.assert_allclose(geom(target, e, te), geom(fref, e, t), rtol=0, atol=1e-9)
    return row | dict(symbols=graph.symbols, edges=[(int(i), int(j), x.tolist()) for (i, j), x in zip(e, te, strict=True)],
                      raw_edges=graph.edges, native_offset=k.tolist(), Fref=target.tolist(),
                      Y=(f0 + translation_residual(target - f0)).tolist(),
                      HY=np.linalg.cholesky(href @ href.T).tolist())


class Boundary(Exception):
    pass


class Deadline(BaseException):
    pass


def interrupt(signum, frame):
    raise Deadline("native/certificate case exceeded 35 seconds")


def init_worker():
    from slices import core
    global decoder, state
    scratch = ROOT / "logs/native_workers"
    scratch.mkdir(exist_ok=True)
    os.chdir(tempfile.mkdtemp(prefix="worker_", dir=scratch))
    decoder = core.SLICES(graph_method="econnn", relax_model="none")
    original_opt = core.fmin_l_bfgs_b
    original_coords = decoder.get_coordinates
    state = {}

    def optimizer(*args, **kwargs):
        result = original_opt(*args, **kwargs)
        state["opt"] = (kwargs["args"], result[0])
        return result

    def coordinates(*args, **kwargs):
        result = original_coords(*args, **kwargs)
        state.setdefault("stage1_s", perf_counter() - state["started"])
        return result

    def capture(structure):
        state["stage12_s"] = perf_counter() - state["started"]
        state["handoff"] = structure
        raise Boundary()

    core.fmin_l_bfgs_b = optimizer
    decoder.get_coordinates = coordinates
    decoder.relax = decoder.relax_large_cell1 = decoder.relax_large_cell2 = capture
    signal.signal(signal.SIGALRM, interrupt)


def certify(task):
    meta, row = task
    t_start = perf_counter()
    trace = io.StringIO()
    report = dict(meta, admission="REJECTED")
    signal.alarm(35)
    try:
        with redirect_stdout(trace), redirect_stderr(trace):
            q = Graph.from_edges(*row["graph"])
            ref = Structure.from_str(row["cif"], fmt="cif", primitive=False)
            if len(ref) != len(q.symbols) or Counter(symbols(ref)) != Counter(q.symbols):
                report["reason"] = "REFERENCE_NOT_SAME_NODE_MULTISET"
                return report, None
            g = reference_graph(ref)
            proof = equivalent(g, q, candidate_cap=20000, map_cap=3000)
            if proof.verdict != "EQUAL":
                report["reason"] = "REFERENCE_GRAPH_" + proof.verdict
                return report, None
            f, h = transfer(ref.frac_coords, ref.lattice.matrix, g, q, proof)
            if pair(ref, Structure(h, q.symbols, f), make_matcher(False)) != (True, False):
                raise ValueError("transferred reference differs at strict matching tolerance")
            np.random.seed(int(meta["raw_sha"][:8], 16))
            decoder.unstable_graph = False
            decoder.from_SLICES(row["raw"], strategy=4, fix_duplicate_edge=True)
            state.clear()
            state["started"] = perf_counter()
            stages, code = decoder.to_structures()
            if code != 0 or len(stages) != 2 or stages[-1] is not state.get("handoff"):
                raise ValueError(f"did not reach native Stage 2 boundary, code={code}, stages={len(stages)}")
            first, second = stages
            assert symbols(first) == symbols(second) == q.symbols
            ne = np.array(decoder.edge_indices, dtype=int)
            nt = np.array(decoder.to_jimages, dtype=int)
            assert Graph.from_edges(q.symbols, [(i, j, x) for (i, j), x in zip(ne, nt, strict=True)]).edges == q.edges
            if "opt" in state:
                args, end = state["opt"]
                chart = tree_build(ne, len(q.symbols), tree_raw_saved(args))
                k = tree_potential(chart, ne, nt)
                objective = GeometryObjective(args)
                _, z, metric = objective.unpack(end)
                raw = geom(second.frac_coords - k, ne, nt)
                err = np.max(abs((raw - objective.c - objective.t @ z) @ second.lattice.matrix))
                np.testing.assert_allclose(second.lattice.matrix @ second.lattice.matrix.T, metric, rtol=1e-9, atol=1e-9)
                if err > 1e-8:
                    raise ValueError(f"native gauge error {err}")
            elif len(q.symbols) == 1:
                k = np.zeros((1, 3), dtype=int)
                err = 0.
            else:
                raise ValueError("no native optimizer chart to authenticate multiple nodes")
            e, t = split_edges(q.edges)
            coordinates = dict(id=meta["id"], fold=meta["fold"], e2=meta["e2"], origin="P120",
                               composition=meta["comp"], raw_sha=meta["raw_sha"], cif_sha=meta["cif_sha"],
                               F0=first.frac_coords.tolist(), H0=clean_cell(first).tolist(),
                               F1=second.frac_coords.tolist(), H1=clean_cell(second).tolist(),
                               stage1_s=state["stage1_s"], stage12_s=state["stage12_s"],
                               label_index_into_query=list(proof.node_map), native_gauge_error_A=float(err))
            final = bound(coordinates, q, e, t, k, f, h)
            return report | {"admission": "ADMITTED", "native_gauge_error_A": float(err)}, final
    except (Exception, Deadline) as e:
        report.update(reason=type(e).__name__ + ": " + str(e), native_tail=trace.getvalue()[-1400:])
        return report, None
    finally:
        signal.alarm(0)
        report["wall_s"] = perf_counter() - t_start


def main():
    start = perf_counter()
    chosen, historical = bind_panel()
    folds = Counter(r["fold"] for r in historical)
    admission = []
    with (DATA / "pairs.jsonl").open("x", buffering=1) as main_pairs, \
         (DATA / "reserve_i03.jsonl").open("x", buffering=1) as reserve, \
         (DATA / "admission_journal.jsonl").open("x", buffering=1) as audit:
        for r in historical:
            append(main_pairs, r)
        with ProcessPoolExecutor(max_workers=12, initializer=init_worker) as pool:
            for idx, (record, r) in enumerate(pool.map(certify, chosen), 1):
                admission.append(record)
                append(audit, record)
                if r:
                    folds[r["fold"]] += 1
                    append(reserve if r["fold"] == "reserve" else main_pairs, r)
                if idx % 32 == 0:
                    print(idx, dict(folds), round(perf_counter() - start, 1), flush=True)
    emit("pair_admission.csv", [{k: v for k, v in r.items() if k != "native_tail"} for r in admission])
    save("data_summary.json", dict(folds=dict(folds), selected=Counter(m["fold"] for m, _ in chosen),
                                  admission=Counter(r["admission"] for r in admission), historical=len(historical),
                                  elapsed_s=perf_counter()-start, main_pairs_sha=digest((DATA/"pairs.jsonl").read_bytes())))
    print("PAIRING COMPLETE", folds, flush=True)


if __name__ == "__main__":
    main()
