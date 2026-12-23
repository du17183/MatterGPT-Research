"""Reconstruct each not-routed proposal once, outside the timed three-slot run."""
from argparse import ArgumentParser
import json
from pathlib import Path
import subprocess
import sys
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
EXPERIMENTS = ROOT.parent
REF = ROOT.parents[3] / "slices-inverse-generation"


def read(path):
    return json.loads(path.read_bytes())


def main(phase):
    config = read(ROOT / "config" / f"{phase}.json")
    for block, case in config["cohorts"].items():
        for arm in case["order"]:
            stem = f"{phase}-{block}-{arm}"
            online = ROOT / "raw" / stem
            assert read(online / "runtime.json")["arm"] == "b3"
            emitted = online.with_name(stem + "-generate")
            prepared = online.with_name(stem + "-complement-input")
            result = online.with_name(stem + "-complement")
            if (result / "runtime.json").is_file():
                continue
            if result.exists():
                raise RuntimeError(f"Unfinished diagnostic run: {result}")
            prepared.mkdir(exist_ok=True)
            for i in range(config["targets_per_block"]):
                data = read(emitted / "proposal-ledger" / f"{i:03d}.json")
                kept = set(data["selected"])
                assert len(data["proposals"]) == 6 and len(kept) == 3
                unchosen = [dict(row, draw=slot) for slot, row in enumerate(
                    row for j, row in enumerate(data["proposals"]) if j not in kept)]
                path = prepared / f"pool_{i:03d}.json"
                path.write_text(json.dumps(dict(requests=unchosen, metrics=dict(
                    start=perf_counter(), requests=3, diagnostic=True)), indent=2) + "\n")
            cmd = ["taskset", "-c", "0,2,4,6,8,10,12,14,16", sys.executable, "-B",
                   str(EXPERIMENTS / "innovation2-q01-oracle/src/reconstruct_all.py"),
                   str(EXPERIMENTS / "GPU_RECON_4090"), str(REF), "fenced", str(prepared), str(result),
                   "--roster", str(ROOT / "config" / f"roster-{block}.json"),
                   "--pools", str(config["targets_per_block"]), "--workers", "6", "--arm", "b3"]
            print(stem, "untimed three remaining B3 requests per composition", flush=True)
            with result.with_suffix(".log").open("w") as log:
                subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, check=True)


if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("phase", choices=("pilot", "holdout"))
    main(parser.parse_args().phase)
