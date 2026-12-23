"""Compare quality against every prespecified strong control on the same target tape."""
from argparse import ArgumentParser
import json
from pathlib import Path
from statistics import mean
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "innovation2-wave3/src"))
from assess_pipeline import METRICS, bootstrap


def main():
    parser = ArgumentParser()
    parser.add_argument("experiment", type=Path)
    args = parser.parse_args()
    raw = args.experiment / "raw"
    frozen = json.loads((args.experiment / "config/303-protocol.json").read_bytes())
    protocol = frozen["independent"]
    quality = json.loads((raw / "303-blind-quality.json").read_bytes())
    generation = json.loads((raw / "303-blind-generate/results.json").read_bytes())
    prefix = "303-blind-p96-"
    arms = {name.removeprefix(prefix): value for name, value in quality["arms"].items()}
    summary = {}
    for arm in {*protocol["controls"], protocol["primary"], protocol["transformer_candidate"],
                *protocol["exploratory"]}:
        receipt = arms[arm]
        assert len(receipt["pools"]) == protocol["targets"]
        assert all(pool["requests"] == protocol["per_target"] for pool in receipt["pools"])
        clocks = [row["wall_s"] for row in generation["measurements"] if row["mode"] == arm]
        assert len(clocks) == protocol["targets"]
        summary[arm] = dict(**receipt["totals"], decoding_mean_per_pool_s=mean(clocks))
    comparisons = {}
    controls = {"arithmetic-graph": ["iid", "arithmetic-id", "arithmetic-tour"],
                "arithmetic-hidden": protocol["controls"] + ["arithmetic-graph"]}
    for candidate, baselines in controls.items():
        for baseline in baselines:
            a, b = arms[candidate]["pools"], arms[baseline]["pools"]
            for ca, cb in zip(a, b, strict=True):
                assert all(ca[k] == cb[k] for k in ("target", "requests", "seeds", "source_tapes"))
            effects = {key: bootstrap(a, b, key) for key in METRICS if key != "requests"}
            quality_fields = ("reasonable", "alignn_joint", "selected_unique")
            unique = effects["unique"]
            qualifies = unique["gain_pp"] >= frozen["acceptance"]["minimum_gain_pp"] and unique["ci95_pp"][0] > 0
            no_aggregate_regression = all(effects[key]["gain_pp"] >= 0 for key in quality_fields)
            comparisons.setdefault(candidate, {})[baseline] = dict(
                effects=effects, primary_statistical_pass=qualifies,
                no_guardrail_regression=no_aggregate_regression,
                passes_both=qualifies and no_aggregate_regression)
    evidence = dict(gpu=generation["GPU"], summary=dict(sorted(summary.items())),
                    comparisons=comparisons,
                    qualifies={arm: all(x["passes_both"] for x in v.values()) for arm, v in comparisons.items()})
    (raw / "303-blind-strong-controls.json").write_text(json.dumps(evidence, indent=2) + "\n")


if __name__ == "__main__":
    main()
