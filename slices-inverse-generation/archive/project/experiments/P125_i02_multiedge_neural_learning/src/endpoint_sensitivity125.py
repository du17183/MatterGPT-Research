"""Restore finite coordinate metrics on the native CIF serialization failure."""
import numpy as np
from prep125 import DATA, journal, save
from evaluate125 import comparison, panel_stats, gates
from train125 import rms, spd_error


def main():
    panel = {r["id"]: r for r in journal(DATA/"pairs.jsonl") if r["fold"] == "test"}
    metrics = journal(DATA/"gnn/endpoint_metrics.jsonl")
    remediated = []
    for r in metrics:
        if r["arm"] == "B4" and r["status"] == "FAIL":
            x = panel[r["id"]]
            r["fractional_rms"] = rms(np.array(x["F0"]), np.array(x["Y"]))
            r["cell_metric"] = spd_error(np.array(x["H0"]), np.array(x["HY"]))
            remediated.append(r["id"])
    assert len(remediated) == 1
    arms = {a: [r for r in metrics if r["arm"] == a] for a in ("B0", "B1", "B4", "B5")}
    out = dict(summary={k: panel_stats(v) for k, v in arms.items()},
               comparisons={a+"-"+b: comparison(arms, a, b)
                            for a, b in [("B0","B4"), ("B1","B4"), ("B0","B5"), ("B1","B5"), ("B1","B0")]},
               restored_continuous_only=remediated)
    out["gate"] = gates(out)
    save("native_failure_sensitivity.json", out)


if __name__ == "__main__":
    main()
