"""Descriptive paired archive bootstrap. No model or geometry evaluation."""
from collections import defaultdict
from itertools import groupby
import numpy as np
from core166 import ROOT, csv_rows, table


def interval(groups, seed=1662026, repetitions=20000):
    data = np.array(groups, dtype=np.float64)
    rng = np.random.default_rng(seed)
    indices = rng.integers(len(data), size=(repetitions, len(data)))
    replicate = data[indices].sum(axis=1)
    estimates = replicate[:, 0] / replicate[:, 1]
    low, high = np.quantile(estimates, [0.025, 0.975])
    return dict(point=data[:, 0].sum() / data[:, 1].sum(),
                ci_low=low, ci_high=high, clusters=len(data),
                repetitions=repetitions, bootstrap_seed=seed)


arch = next(ROOT.glob("P160_N11_*"))
search = next(ROOT.glob("P163_N17_*"))
rows = csv_rows(arch / "P160_N11_Pruning_Results.csv")
archive_groups = defaultdict(lambda: defaultdict(lambda: [0, 0]))
for row in rows:
    key = archive_groups[row["cohort"]][row["target"]]
    key[0] += row["e2_seen_prior"] == "True"
    key[1] += not row["parse_error"]
table(arch / "N11_Target_Bootstrap.csv",
      [dict(cohort=c, **interval(list(gr.values()))) for c, gr in archive_groups.items()])

rows = csv_rows(search / "N17_Per_Pool_Results.csv")
pareto_groups = defaultdict(lambda: defaultdict(lambda: [0, 0]))
for row in rows:
    key = pareto_groups[row["cohort"], row["role"]][row["target"]]
    key[0] += int(row["good_e3_minus_D4"])
    key[1] += 1
table(search / "N17_Target_Bootstrap.csv",
      [dict(cohort=c, role=m, **interval(list(gr.values())))
       for (c, m), gr in pareto_groups.items()])
