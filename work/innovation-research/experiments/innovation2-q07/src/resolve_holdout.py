"""Materialize held-out scheduling only for an arm that passed the frozen pilot gate."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads(path.read_bytes())


def main():
    pilot = read(ROOT / "raw/pilot-comparison.json")
    passing = [arm for arm, record in pilot["gates"].items() if record["passed"]]
    if not passing:
        print("STOP: no pilot arm passed")
        return
    passed = max(passing, key=lambda arm: (pilot["gates"][arm]["throughput_gain_pct"],
                                          pilot["gates"][arm]["volume_gain_pct"], arm))
    config = read(ROOT / "config/holdout-planned.json")
    for case in config["cohorts"].values():
        first = case.pop("runs_first")
        case["order"] = ["g0", passed] if first == "g0" else [passed, "g0"]
    config["passed_arm"] = passed
    path = ROOT / "config/holdout.json"
    text = json.dumps(config, indent=2) + "\n"
    if path.exists() and path.read_text() != text:
        raise RuntimeError("Held-out schedule differed from the saved schedule")
    path.write_text(text)
    print("Holdout sealed for", passed)


if __name__ == "__main__":
    main()
