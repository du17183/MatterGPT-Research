"""Frozen paired neural versus native geometry evaluation."""
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from time import perf_counter
import argparse

import numpy as np
from pymatgen.core import Structure

from prep125 import DATA, ROOT, append, geom, journal, split_edges, emit, save
from evaluate122 import evaluate as evaluate122


def endpoint(task):
    r, p = task
    q = r | {"edges": r["raw_edges"]}
    row = evaluate122((q, p)) | {"e2_class": r["e2"]}
    f = np.asarray(p["F"])
    h = np.asarray(p["H"])
    e, t = split_edges(r["edges"])
    d = geom(f, e, t) @ h
    label = geom(np.asarray(r["Fref"]), e, t) @ np.asarray(r["HY"])
    delta = np.linalg.norm(d, axis=1) - np.linalg.norm(label, axis=1)
    row["edge_MAE_A"] = float(np.abs(delta).mean()) if len(delta) else None
    return row


def panel_stats(rows):
    out = dict(n=len(rows), failed=sum(r["status"] != "OK" for r in rows))
    for key in ("fractional_rms", "cell_metric", "edge_MAE_A", "minimum_A", "model_s", "recorded_native_s", "evaluation_s"):
        data = [r[key] for r in rows if r.get(key) is not None]
        out[key] = float(np.mean(data)) if data else None
    for key in ("match", "legality", "cif_parse"):
        out[key] = sum(r[key] for r in rows)
    out["graph"] = dict(Counter(r["e2"] for r in rows))
    return out


def comparison(by_arm, candidate, baseline):
    a = {r["id"]: r for r in by_arm[candidate]}
    b = {r["id"]: r for r in by_arm[baseline]}
    assert set(a) == set(b)
    groups = defaultdict(list)
    for k in sorted(a):
        x, y = a[k], b[k]
        if x.get("fractional_rms") is not None and y.get("fractional_rms") is not None:
            groups[y["e2_class"]].append((y["fractional_rms"]-x["fractional_rms"], y["fractional_rms"],
                                          y["cell_metric"]-x["cell_metric"], y["cell_metric"]))
    dif = np.array([np.sum(v, axis=0) for v in groups.values()])
    count = np.array(list(map(len, groups.values())))
    rng = np.random.default_rng(12503)
    sample = rng.integers(len(dif), size=(4000, len(dif)))
    boot = dif[sample].sum(axis=1)/count[sample].sum(axis=1)[:, None]
    d, den, z, spd = dif.sum(axis=0)/count.sum()
    ci = lambda samples: np.quantile(samples, [0.025, 0.975]).tolist()
    guard = {key: sum(int(a[k][key])-int(b[k][key]) for k in a)/len(a)
             for key in ("match", "legality", "cif_parse")}
    return dict(n_requested=len(a), n_continuous_pairs=int(count.sum()), rms_gain_abs=float(d),
                rms_gain_pct=float(d/den), rms_gain_abs_ci=ci(boot[:, 0]),
                rms_gain_pct_ci=ci(boot[:, 0]/boot[:, 1]), spd_gain_pct=float(z/spd),
                spd_gain_abs=float(z), spd_gain_abs_ci=ci(boot[:, 2]), guards=guard)


def evaluate_panel(rows, predictions, where):
    start = perf_counter()
    where.mkdir(exist_ok=True)
    ids = {r["id"]: r for r in rows}
    for r in rows:
        predictions.extend([dict(arm="B4", id=r["id"], F=r["F0"], H=r["H0"], recorded_native_s=r["stage1_s"]),
                            dict(arm="B5", id=r["id"], F=r["F1"], H=r["H1"], recorded_native_s=r["stage12_s"])])
    groups = defaultdict(list)
    by_arm = defaultdict(list)
    for p in predictions:
        groups[p["arm"]].append(p["id"])
    assert all(len(v) == len(ids) and set(v) == set(ids) for v in groups.values())
    tasks = [(ids[p["id"]], p) for p in predictions]
    with ProcessPoolExecutor(max_workers=12) as pool:
        for y in pool.map(endpoint, tasks, chunksize=5):
            by_arm[y["arm"]].append(y)
    with (where/"endpoint_metrics.jsonl").open("x") as f:
        for arm, results in sorted(by_arm.items()):
            for r in results:
                append(f, r)
    comparison_pairs = [(arm, native) for arm in sorted(by_arm) if arm not in ("B4", "B5")
                        for native in ("B4", "B5")]
    comparison_pairs += [("B1", "B0")] if set(("B0", "B1")) <= by_arm.keys() else []
    comparison_pairs += [("B3", "B2"), ("B3", "B1"), ("B2", "B0")] if "B3" in by_arm else []
    return dict(summary={k: panel_stats(v) for k, v in sorted(by_arm.items())},
                comparisons={a+"-"+b: comparison(by_arm, a, b) for a, b in comparison_pairs},
                elapsed_s=perf_counter()-start)


def gates(results):
    comparisons = results["comparisons"]
    representation = comparisons["B1-B0"]
    native = comparisons["B1-B4"]
    rep_ok = (representation["rms_gain_pct"] >= .05 and representation["rms_gain_pct_ci"][0] > 0
              and min(representation["guards"][k] for k in ("legality", "match")) >= -.05
              and representation["spd_gain_pct"] >= -.05
              and representation["n_continuous_pairs"] == representation["n_requested"])
    native_harm = native["rms_gain_pct"] <= -.05 and native["rms_gain_pct_ci"][1] < 0
    native_positive = (native["rms_gain_pct"] > 0 and
                       min(native["guards"][k] for k in ("legality", "match")) >= 0)
    status = "GO" if rep_ok and native_positive else ("CONDITIONAL GO" if rep_ok and not native_harm else "STOP")
    return dict(status=status, representation_pass=rep_ok, substantial_native_harm=native_harm,
                native_rms_and_safety_point_gain=native_positive)


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("arms", nargs="+")
    args = cli.parse_args()
    rows = [r for r in journal(DATA/"pairs.jsonl") if r["fold"] == "test"]
    preds = [r for a in args.arms for r in journal(DATA/f"{a}_predictions.jsonl")]
    name = "transformer" if "B3" in args.arms else "gnn"
    result = evaluate_panel(rows, preds, DATA/name)
    result["gate"] = gates(result)
    save(f"{name}_result.json", result)
    print(result["gate"], flush=True)


if __name__ == "__main__":
    main()
