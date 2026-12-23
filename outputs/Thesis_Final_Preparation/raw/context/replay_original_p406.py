"""Recalculate P406 timing and identity metrics from restored P405 receipts and CIF bytes."""

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

import numpy as np

from replay_public_metrics import ROOT, frozen_function, read_rows


def digest(data):
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("extracted", type=Path, help="directory extracted from p406-paired-results.tar.gz")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    manifest = args.extracted / "_migration_manifest_p406-paired-results.csv"
    for row in read_rows(manifest):
        file = args.extracted / row["path"]
        assert file.resolve().is_relative_to(args.extracted.resolve()) and not file.is_symlink()
        data = file.read_bytes()
        assert len(data) == int(row["size"]) and digest(data) == row["sha256"], file

    phase = next((args.extracted / "experiments").glob("P401_P406_*"))
    roster = json.loads((phase / "manifests/independent.json").read_bytes())
    assert len(roster) == len({row["composition"] for row in roster}) == 58
    sources = next(ROOT.glob("P401_P406_*"))
    scope = {"np": np}
    analyze = sources / "src/analyze.py"
    for name in ("equal_solver", "exact", "intervals"):
        frozen_function(analyze, name, scope)
    expected = read_rows(next(sources.glob("P405_*/P405_Paired_Effects.csv")))

    detail = []
    result = {}
    for protocol in ("native", "hard"):
        timing = {"serial": [], "original": []}
        rows = []
        for case in roster:
            record_dir = phase / "raw" / f"p405_{protocol}" / digest(case["id"].encode())
            records = {}
            for arm in ("serial", "original", "numpy", "unordered"):
                directory = record_dir / f"{protocol}_{arm}"
                record = json.loads((directory / "receipt.json").read_bytes())
                assert record["case"] == case["id"] and record["arm"] == f"{protocol}_{arm}"
                cifs = list((directory / "structures").glob("*.cif"))
                if record["cif_sha"]:
                    assert len(cifs) == 1
                    cif_bytes = cifs[0].read_bytes()
                    assert digest(cif_bytes) == record["cif_sha"]
                else:
                    assert not cifs
                    cif_bytes = None
                records[arm] = record, cif_bytes
            serial, a_cif = records["serial"]
            candidate, b_cif = records["original"]
            trace_equal = scope["exact"](serial, candidate)
            cif_equal = a_cif == b_cif if a_cif is not None and b_cif is not None else None
            assert serial["status"] == candidate["status"]
            timing["serial"].append(serial["wall_s"])
            timing["original"].append(candidate["wall_s"])
            rows.append(dict(
                protocol=protocol, case_id=case["id"], status=candidate["status"],
                trajectory_exact=trace_equal, cif_bytes_exact=cif_equal,
                numpy_trajectory_exact=scope["exact"](serial, records["numpy"][0]),
                unordered_trajectory_exact=scope["exact"](serial, records["unordered"][0]),
                serial_seconds=serial["wall_s"], b3_seconds=candidate["wall_s"],
                serial_physical_evaluations=sum(x["physical_scalar_evaluations"] for x in serial["optimizer"]),
                b3_physical_evaluations=sum(x["physical_scalar_evaluations"] for x in candidate["optimizer"]),
            ))
        measurements = scope["intervals"](timing["serial"], timing["original"])
        reference = next(
            row for row in expected if row["protocol"] == protocol and row["stratum"] == "all"
            and row["reference"] == f"{protocol}_serial" and row["candidate"] == f"{protocol}_original"
            and row["metric"] == "end_s"
        )
        for key in ("effect", "lo", "hi"):
            assert math.isclose(measurements[key], float(reference[key]), abs_tol=1e-13, rel_tol=0), (protocol, key)
        for metric, value in (("trajectory_exact", 51), ("cif_bytes_exact", 51), ("numpy_trajectory_exact", 23)):
            count = sum(row[metric] is True for row in rows)
            assert count == value, (protocol, metric, count)
            measurements[metric] = count
        measurements["family_or_unsolved"] = sum(row["trajectory_exact"] is None for row in rows)
        result[protocol] = measurements
        detail.extend(rows)

    args.output.mkdir()
    (args.output / "p406_original_metrics.json").write_text(json.dumps(result, indent=2) + "\n")
    with (args.output / "p406_per_case.csv").open("x", newline="") as output:
        writer = csv.DictWriter(output, detail[0])
        writer.writeheader()
        writer.writerows(detail)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
