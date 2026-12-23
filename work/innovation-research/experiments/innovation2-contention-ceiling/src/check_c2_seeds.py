"""Replay the frozen CPU C2 rules for the 144 paired reference proposals."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / "innovation2-routing-confirm/src"))
from verify import check_c2, Grammar, Masks, snapshot


def read(path):
    return json.loads(path.read_bytes())


def main():
    setup = read(snapshot)
    grammar = Grammar(setup["stoi"])
    mask = Masks(grammar)
    counts = Counter()
    blocks = read(ROOT / "config/r1.json")["cohorts"]
    for block, specification in blocks.items():
        source = read(ROOT / "config" / f"roster-{block}.json")
        for i, target in enumerate(source):
            root = ROOT / "raw" / f"r1-{block}-b6g6" / f"pool_{i:03d}"
            rows = read(root/"queue.json")
            tapes = np.random.default_rng(specification["seed"]+i).random((3,416))
            for slot, (row, tape) in enumerate(zip(rows, tapes, strict=True)):
                assert row["tape_sha"] == sha256(tape.astype("<f8").tobytes()).hexdigest()
                check_c2(row, target, grammar, mask, counts)
                counts["native_pass"] += row["native_parse"]
    assert counts["proposals"] == 144
    out = dict(reference_checked=counts, frozen_source_sha=setup["stamps"])
    (ROOT/"raw/c2-reference.json").write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out))


if __name__ == "__main__":
    main()
