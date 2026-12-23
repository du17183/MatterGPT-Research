"""Recalculate headline metrics from the frozen public per-request and aggregate tables."""

import argparse
import ast
import csv
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[1] / "archive/project/experiments"


def read_rows(path):
    with path.open(newline="", encoding="utf-8") as source:
        return list(csv.DictReader(source))


def frozen_function(path, name, scope):
    """Load the original numerical function without running historical module setup."""
    module = ast.parse(path.read_bytes(), filename=str(path))
    function = next(node for node in module.body if getattr(node, "name", None) == name)
    exec(compile(ast.Module(body=[function], type_ignores=[]), str(path), "exec"), scope)
    return scope[name]


def p116():
    from scipy.stats import t

    phase = next(ROOT.glob("P116_*"))
    test = phase / "data/test"
    observed = {}
    for row in read_rows(test / "selection_ledger.csv"):
        policy, request = row["id"].split(":", 1)
        key = int(row["seed"]), row["target"], int(row["draw"]), policy
        value = (request, row["valid"] == "True")
        assert row["valid"] in {"True", "False"}
        assert key not in observed or observed[key] == value, key
        observed[key] = value
    targets = sorted({key[1] for key in observed})
    seeds = [9301, 9302, 9303]
    assert len(targets) == 128
    assert len(observed) == len(targets) * len(seeds) * 8 * 2
    assert all(
        observed[seed, target, draw, "C0"][0] == observed[seed, target, draw, "C2"][0]
        for seed in seeds for target in targets for draw in range(8)
    )

    def ratios(policy, roster):
        return np.array([
            [sum(observed[seed, target, draw, policy][1] for draw in range(8)) / 8 for target in roster]
            for seed in seeds
        ])

    estimate = frozen_function(
        next(ROOT.glob("P115_*/src/analyze115.py")),
        "block_estimate",
        {"np": np, "t": t, "sqrt": math.sqrt},
    )
    archived = json.loads((test / "effects.json").read_text())
    categories = {
        row["target_id"]: row["category"] for row in read_rows(phase / "reports/P116_Test_Set_Manifest.csv")
        if row["panel"] == "test"
    }
    assert set(categories) == set(targets)
    results = {}
    for label in ("all", "A", "B"):
        roster = [target for target in targets if label == "all" or categories[target] == label]
        baseline, constrained = (ratios(policy, roster) for policy in ("C0", "C2"))
        rng = np.random.default_rng(1152026)
        n = len(roster)
        bootstrap = rng.multinomial(n, np.repeat(1 / n, n), size=20000).astype(float)
        signs = (2 * rng.integers(0, 2, size=(20000, n)) - 1).astype(float)
        actual = estimate(baseline, constrained, bootstrap, signs)
        expected = next(
            row for row in archived[label]
            if row["layer"] == "pool" and row["contrast"] == "C2−C0" and row["metric"] == "valid"
        )
        for key in ("base", "delta", "ci95", "by_seed"):
            np.testing.assert_allclose(actual[key], expected[key], rtol=0, atol=1e-13)
        results[label] = dict(
            targets=n,
            requests_per_arm=baseline.size * 8,
            reasonable_cif_c0=int(baseline.sum() * 8),
            reasonable_cif_c2=int(constrained.sum() * 8),
            **actual,
        )
    return results


def p406():
    phase = next(ROOT.glob("P401_P406_*"))
    published = next(phase.glob("P405_*/P405_Strong_Baseline_Results.csv"))
    pairs = defaultdict(dict)
    for row in read_rows(published):
        assert row["arm"] not in pairs[row["case"]]
        pairs[row["case"]][row["arm"]] = row
    assert len(pairs) == 58
    intervals = frozen_function(phase / "src/analyze.py", "intervals", {"np": np})
    expected = read_rows(published.with_name("P405_Paired_Effects.csv"))
    results = {}
    for protocol in ("native", "hard"):
        arms = [f"{protocol}_{name}" for name in ("serial", "original", "numpy")]
        reference, candidate, numpy_control = zip(*(tuple(rows[arm] for arm in arms) for rows in pairs.values()))
        actual = intervals(
            [float(row["end_s"]) for row in reference], [float(row["end_s"]) for row in candidate],
        )
        summary = next(
            row for row in expected
            if row["reference"] == arms[0] and row["candidate"] == arms[1]
            and row["stratum"] == "all" and row["metric"] == "end_s"
        )
        for key in ("effect", "lo", "hi", "median"):
            assert math.isclose(actual[key], float(summary[key]), rel_tol=0, abs_tol=1e-13), (protocol, key)
        counts = Counter(row["status"] for row in candidate)
        comparisons = {
            "solved": sum(row["complete_solver"] == "True" for row in candidate),
            "exact_trace": sum(row["trace_exact"] == "True" for row in candidate),
            "both_cif": sum(row["both_cif"] == "True" for row in candidate),
            "exact_cif": sum(row["bytes"] == "True" for row in candidate),
            "structure_match": sum(row["match"] == "True" for row in candidate),
            "numpy_exact_trace": sum(row["trace_exact"] == "True" for row in numpy_control),
        }
        assert list(comparisons.values()) == [51, 51, 51, 51, 51, 23]
        results[protocol] = dict(status_counts=counts, **actual, **comparisons)
    return results


def p410():
    phase = next(ROOT.glob("P407_P410_*/P410_final_thesis_experiments"))
    table = {row["arm"]: row for row in read_rows(phase / "P410_System_Four_Arm_Results.csv") if row["phase"] == "formal"}
    runtime = {
        row["arm"]: row for row in read_rows(phase / "P410_End_to_End_Runtime.csv") if row["phase"] == "formal"
    }
    budget = {
        row["arm"]: int(row["reasonable_unique"]) for row in read_rows(phase / "P410_Fixed_Budget_Results.csv")
        if row["phase"] == "formal" and float(row["budget_s"]) == 152
    }
    raw_rate = {arm: int(row["raw_valid_count"]) / int(row["requests"]) for arm, row in table.items()}
    unique = {arm: int(row["d4_unique_across_checkpoints_per_target"]) / int(row["output_slots"]) for arm, row in table.items()}
    b3_reduction = {
        mode: 1 - float(runtime[new]["physical_cpu_reconstruction_service_s"])
        / float(runtime[old]["physical_cpu_reconstruction_service_s"])
        for mode, old, new in (("C0", "A0", "A2"), ("C2", "A1", "A3"))
    }
    throughput = {
        arm: 60 * int(row["d4_unique_across_checkpoints_per_target"]) / float(runtime[arm]["replay_end_to_end_wall_s"])
        for arm, row in table.items()
    }
    for arm, row in runtime.items():
        assert math.isclose(throughput[arm], float(row["replay_d4_reasonable_unique_per_min"]))
    return dict(
        reasonable_cif_rate=raw_rate, d4_unique_per_slot=unique, b3_service_reduction=b3_reduction,
        replay_unique_cif_per_min=throughput, replay_unique_cif_in_152_s=budget,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = {"P116": p116(), "P406": p406(), "P410": p410()}
    with args.output.open("x", encoding="utf-8") as destination:
        json.dump(result, destination, indent=2, ensure_ascii=False)
        destination.write("\n")
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
