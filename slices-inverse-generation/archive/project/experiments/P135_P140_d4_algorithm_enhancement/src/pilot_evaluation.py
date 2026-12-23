"""Evaluate all budget-matched CPU rollouts on the frozen reconstruction chain."""
from collections import defaultdict
from pathlib import Path
import sys

import numpy as np

from shared import DATA, arm, csv_write, dump, emit_gzip, measure, read, sha, take
from pools import comp_key
from static import GATE, compare, features

WORK = DATA / "model_pilot"
ARMS = ("C2", "Temperature", "Nucleus", "Token", "Event", "DBS",
        "QualityDPO", "DiversityDPO", "ShuffledContextDPO", "SetDPO",
        "OfflineMLE", "IndividualRFT", "SharedRFT", "MarginalRFT", "SetWeightedDPO", "DiversityRFT")
CHECK = (("Event", ("C2", "Temperature", "Nucleus", "Token", "DBS")),
         ("SetDPO", ("QualityDPO", "DiversityDPO", "ShuffledContextDPO", "SetWeightedDPO")),
         ("MarginalRFT", ("OfflineMLE", "IndividualRFT", "SharedRFT", "DiversityRFT")))


def assemble():
    mapping = {r["request_id"]: r for r in read(WORK / "Frozen_requests.json")}
    assert len(mapping) == 96
    generated = []
    sources = {}
    for a in ARMS:
        receipt = read(WORK / (a + "_receipt.json"))
        path = WORK / (a + "_outputs.json")
        rows = read(path)
        assert len(rows) == receipt["requests"] == len(mapping)
        assert {r["request_id"] for r in rows} == set(mapping)
        for x in rows:
            z = mapping[x["request_id"]]
            for k in ("target_id", "draw_index", "rng", "reconstruction_seed", "tape_sha256",
                      "condition", "atom_symbols", "prompt", "training_seed", "sampling_seed"):
                assert x[k] == z[k], (a, x["request_id"], k)
            assert x["policy"] == a
        generated.extend(rows)
        sources[a] = {"sha256": sha(path), "receipt": receipt}
    assert len({x["record_id"] for x in generated}) == len(generated)
    assert len({x["receipt"]["checkpoint_sha256"] for x in sources.values()}) == 1
    dump(WORK / "generated.json", generated)
    dump(WORK / "assembly_receipt.json", dict(arms=sources, total=len(generated), paired_requests=len(mapping),
                                              generated_sha256=sha(WORK / "generated.json")))


def row(pool, method, picks, steps):
    r = measure(pool, picks, 8)
    f = features(pool)
    n = len(picks)
    return dict(r, method=method, pool_id=pool["pool_id"], target=pool["target_id"],
                composition=pool["comp_key"], seed=pool["seed"],
                fallback_rate=sum(x["reason"] == "quality-fallback" for x in steps) / n,
                outlier=float(f["outlier"][picks].mean()),
                min_pairwise=min(f["d"][j, k] for i, j in enumerate(picks) for k in picks[i+1:]),
                mean_P0_error=float(f["errors"][picks].mean()))


def corrected(rows, lhs, rhs, n):
    metrics = compare(rows, lhs, rhs)
    pairs = defaultdict(dict)
    for r in rows:
        if r["method"] in (lhs, rhs):
            pairs[(r["composition"], r["pool_id"])][r["method"]] = r
    by_comp = defaultdict(list)
    for (c, _), p in pairs.items():
        by_comp[c].append(p[lhs]["unique_ratio"] - p[rhs]["unique_ratio"])
    diff = np.asarray([np.mean(d) for d in by_comp.values()])
    rng = np.random.default_rng(13501)
    sims = diff[rng.integers(len(diff), size=(20000, len(diff)))].mean(axis=1)
    metrics["family_ci"] = np.quantile(sims, [.025 / n, 1 - .025 / n]).tolist()
    metrics["worthwhile"] = bool(diff.mean() >= .03 and metrics["family_ci"][0] > 0)
    metrics["quality_ni"] = all(metrics["metrics"][k]["lower_simultaneous"] >= -.02 - 1e-12 for k in GATE)
    return metrics


def analyze():
    pools = read(WORK / "pools.json")
    choices = defaultdict(list)
    for p in pools:
        p["comp_key"] = comp_key(p["rows"][0]["composition"])
        p["pool_id"] = p["target_id"] + ":" + str(p["seed"])
        assert len(p["rows"]) == 8
        a = p["policy"]
        choices["RAW"].append(row(p, a, list(range(8)), []))
        for name in ("D2", "D4"):
            ix, steps = take(p["rows"], p["distance"], name, 3, p["seed"], p["target_id"])
            choices[name].append(row(p, a, ix, steps))
    assert all(len(q) == 12 * len(ARMS) for q in choices.values())
    emit_gzip(WORK / "arm_selection.jsonl.gz", [r | {"selection": stage} for stage, rows in choices.items() for r in rows])
    summary = []
    for stage, rows in choices.items():
        for a in ARMS:
            items = [r for r in rows if r["method"] == a]
            stat = {}
            for k in (*GATE, "parsed", "native", "relax", "unique_ratio", "geometry", "angle_geometry", "cluster_coverage",
                      "fallback_rate", "eform_mae", "gap_mae", "joint_hit_if_valid", "mean_P0_error"):
                values = [r[k] for r in items if r.get(k) is not None]
                stat[k] = float(np.mean(values)) if values else None
            summary.append(dict(arm=a, selection=stage, pools=len(items), requests=8*len(items),
                             unique_count=sum(r["e3_unique"] for r in items), **stat))
    csv_write(WORK / "arm_metrics.csv", summary)
    for n, (name, controls) in zip((407, 409, 410), CHECK, strict=True):
        comparisons = {"RAW": [corrected(choices["RAW"], name, c, len(controls)) for c in controls],
                       "D2": [corrected(choices["D2"], name, c, len(controls)) for c in controls],
                       "D4": [corrected(choices["D4"], name, c, len(controls) + int("C2" not in controls))
                              for c in dict.fromkeys((*controls, "C2"))]}
        g1 = all(x["worthwhile"] and x["quality_ni"] for x in comparisons["RAW"])
        g2 = all(x["worthwhile"] and x["quality_ni"] for x in comparisons["D4"])
        out = {"direction": n, "status": "GO" if g1 and g2 else "CONDITIONAL GO" if g1 else "STOP",
               "scope": "single frozen backbone selection and CPU pilot, 12 targets × 8 requests per arm",
               "gate1": g1, "gate2": g2, "comparisons": comparisons, "gpu_h": 0,
               "final_holdout": "NOT_RUN", "full_model_training": "NOT_RUN"}
        if n == 410:
            out["on_policy_rl"] = "NOT_RUN, offline 600-update RFT pilot only"
        dump(arm(n) / "result.json", out)


def main(stage):
    if stage == "assemble":
        assemble()
    elif stage == "reconstruct":
        import reconstruct111 as backend
        backend.D = DATA
        backend.main(WORK.name)
    elif stage in ("p0", "alignn"):
        import property111 as backend
        backend.D = DATA
        backend.main(WORK.name, stage)
    elif stage == "metrics":
        import metrics111 as backend
        backend.D = DATA
        backend.prepare(WORK.name)
    elif stage == "analyze":
        analyze()
    else:
        raise ValueError(stage)


if __name__ == "__main__":
    main(sys.argv[1])
