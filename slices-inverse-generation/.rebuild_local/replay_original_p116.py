"""Replay P116 pairing, frozen selection and bootstrap from the verified original bundle."""

import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

from replay_public_metrics import ROOT, read_rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    phase = args.phase.resolve(strict=True)
    sys.path[:0] = [
        str(next(ROOT.glob(f"P{number}_*/src"))) for number in (116, 115, 111)
    ]
    import analyze116_aligned as frozen

    frozen.M, frozen.D = phase / "manifests", phase / "data"
    pools, generated = frozen.paired("test")
    raw, selected, ledger, _ = frozen.select(pools)
    raw_counts = Counter()
    for row in raw:
        raw_counts[row["decode"]] += round(row["valid"] * 8)
    assert len(generated) == 6144 and len(pools) == 384
    assert dict(raw_counts) == {"C0": 2130, "C2": 2765}

    test = phase / "data/test"
    original_ledger = read_rows(test / "selection_ledger.csv")
    expected = {(row["cell"], row["id"], row["rank"], row["reason"]) for row in original_ledger if row["selected"] == "True"}
    actual = {(row["cell"], row["id"], str(row["rank"]), row["reason"]) for row in ledger if row["selected"]}
    assert actual == expected

    endpoint_rows = json.loads((test / "evaluation/work/endpoint_records.json").read_bytes())
    assert len(endpoint_rows) == len({row["record_id"] for row in endpoint_rows}) == len(generated)
    old_phase = Path("/mnt/datasets-livsyn/dxl/slices_inverse_generation/experiments") / phase.name
    outcomes = Counter()
    for endpoint in endpoint_rows:
        geo = endpoint["geometry"]
        source = generated[endpoint["record_id"]]
        for name in ("token_ids", "slices", "reconstruction_seed", "sampling_seed", "policy", "prompt_sha256"):
            assert endpoint[name] == source[name]
        if geo["valid"]:
            for name, hash_key in (("cif", "cif_sha256"), ("structure_json", "structure_sha256")):
                suffix = Path(geo[name]).relative_to(old_phase)
                actual_hash = hashlib.sha256((phase / suffix).read_bytes()).hexdigest()
                assert actual_hash == geo[hash_key], suffix
            outcomes[source["policy"]] += 1
    assert outcomes == raw_counts

    strata = json.loads((phase / "manifests/test_targets.json").read_bytes())
    categories = {row["target_id"]: row["category"] for row in strata}
    known = json.loads((test / "effects.json").read_bytes())
    result = dict(requests=len(generated), pools=len(pools), reasonable_cif=raw_counts,
                  original_selection_decisions=len(actual), strata={})
    for code in ("all", "A", "B"):
        targets = sorted(target for target, category in categories.items() if code == "all" or code == category)
        raw_stratum = [row for row in raw if row["target"] in targets]
        selected_stratum = [row for row in selected if row["target"] in targets]
        rows = frozen.estimates(raw_stratum, selected_stratum, targets, [9301, 9302, 9303])
        headline = next(row for row in rows if row["layer"] == "pool" and row["contrast"] == "C2−C0" and row["metric"] == "valid")
        expected = next(row for row in known[code] if row["layer"] == "pool" and row["contrast"] == "C2−C0" and row["metric"] == "valid")
        np.testing.assert_allclose(headline["ci95"], expected["ci95"], atol=1e-13, rtol=0)
        np.testing.assert_allclose(headline["delta"], expected["delta"], atol=1e-13, rtol=0)
        result["strata"][code] = headline
    with args.output.open("x", encoding="utf-8") as out:
        json.dump(result, out, indent=2, ensure_ascii=False)
        out.write("\n")
    print(f"P116: 6,144 paired endpoints, {len(actual):,} selection decisions, C0 {raw_counts['C0']} C2 {raw_counts['C2']}")


if __name__ == "__main__":
    main()
