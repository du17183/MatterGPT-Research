"""Verify GPU, composition, weights, RNG lanes, native admission, and frozen C2."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / "innovation2-routing-confirm/src"))
from verify import check_c2, Grammar, Masks, snapshot


def read(path):
    return json.loads(path.read_bytes())


def main():
    c2 = read(snapshot)
    grammar = Grammar(c2["stoi"])
    masks = Masks(grammar)
    totals = Counter()
    per_block = {}
    for line in (ROOT / "config/blocks.txt").read_text().splitlines():
        label, weights, seed = line.split()
        seed = int(seed)
        weights = int(weights)
        folder = ROOT / "raw" / f"block-{label}"
        emitted = folder.with_name(folder.name + "-generate")
        roster = read(ROOT / "config" / f"roster-{label}.json")
        session = read(emitted / "results.json")
        assert read(folder / "runtime.json")["arm"] == "b3"
        assert read(folder / "generation_process.json")["returncode"] == 0
        assert "4090" in session["device"] and len(session["measurements"]) == len(roster) == 8
        counts = Counter()
        for index, target in enumerate(roster):
            doc = read(emitted / f"pool_{index:03d}.json")
            queued = read(folder / f"pool_{index:03d}/queue.json")
            assert queued == doc["requests"] and len(queued) == 6
            assert doc["metrics"] == session["measurements"][index]
            tapes = np.random.default_rng(seed + index).random((6, 416))
            for lane, (row, tape) in enumerate(zip(queued, tapes, strict=True)):
                assert row["target_id"] == target["structure_group"]
                assert row["request_id"] == f"{target['structure_group']}-{lane}"
                assert row["draw"] == lane and row["seed"] == weights
                assert row["sampling_seed"] == seed + index and row["reconstruction_seed"] == seed + index + lane
                assert row["tape_sha"] == sha256(tape.astype("<f8").tobytes()).hexdigest()
                check_c2(row, target, grammar, masks, counts)
                counts["native_pass"] += row["native_parse"]
        totals.update(counts)
        per_block[label] = dict(weights=weights, seed=seed, device=session["device"], checked=counts,
                                checkpoint_identity=session["weights"])
    assert totals["proposals"] == 384
    result = dict(checked=totals, blocks=per_block, frozen_source_sha=c2["stamps"])
    (ROOT / "raw/proposal-audit.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(totals))


if __name__ == "__main__":
    main()
