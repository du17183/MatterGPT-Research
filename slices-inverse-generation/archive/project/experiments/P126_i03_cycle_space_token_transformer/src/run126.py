"""Fit the local and cycle-token variants on a fresh held-out panel."""
import json

import numpy as np
import torch

from cycle126 import CycleNet, ROOT, P125, pack_cycle
from train125 import SEED, UPDATES, fit
from prep125 import digest, journal
from evaluate125 import evaluate_panel, gates


def main():
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    source = P125/"data/pairs.jsonl"
    reserve = P125/"data/reserve_i03.jsonl"
    old = journal(source)
    test = sorted(journal(reserve), key=lambda x: x["id"])
    assert len(test) >= 96
    for k in ("e2", "composition", "cif_sha", "raw_sha"):
        assert not {x[k] for x in old} & {x[k] for x in test}
    rows = {k: sorted([r for r in old if r["fold"] == k], key=lambda x: x["id"])
            for k in ("train", "calibration")}
    rows["test"] = test
    with (ROOT/"manifests/source_binding.json").open("x") as f:
        json.dump({str(p): digest(p.read_bytes()) for p in (source, reserve)}, f, indent=2)
    center = torch.tensor(np.stack([pack_cycle(r, False)["c"] for r in rows["train"]]).mean(0), dtype=torch.float32)
    order = np.random.default_rng(SEED).integers(len(rows["train"]), size=(UPDATES, 16))
    for arm in ("B0", "B1"):
        fit(arm, rows, order, center, pack_row=pack_cycle, make_model=CycleNet, root=ROOT)
    pred = [r for a in ("B0", "B1") for r in journal(ROOT/"data"/f"{a}_predictions.jsonl")]
    result = evaluate_panel(rows["test"], pred, ROOT/"data/evaluation")
    result["gate"] = gates(result)
    with (ROOT/"data/result.json").open("x") as f:
        json.dump(result, f, indent=2, allow_nan=False)
    print(result["gate"], flush=True)


if __name__ == "__main__":
    main()
