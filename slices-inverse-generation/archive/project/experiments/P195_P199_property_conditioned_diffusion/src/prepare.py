"""Lock a graph/label join without opening the sealed P146 cohort."""
import csv
import gzip
import json
from collections import Counter
from pathlib import Path
import numpy as np
from data189 import D as PMD, OLD, read_rows, sha, stable, dump, write_csv

R = Path(__file__).resolve().parents[1]
D = R / "data"
SNAPSHOT = R.parent / "P141_P145_transformer_property_learning/data/dataset_A_snapshot.jsonl.gz"
LABEL_COHORT = "CDVAE_MP20_P81_SINGLE_SNAPSHOT"
KEYS = {"CIF_sha": "cif_sha", "source_seq_sha": "seq_sha", "composition": "composition", "split": "split"}


def prepare():
    rows = list(read_rows())
    manifest = list(csv.DictReader((OLD / "data/split_manifest.csv").open()))
    with gzip.open(SNAPSHOT, "rt") as stream:
        labels = [json.loads(line) for line in stream]
    indexed = {r["id"]: r for r in labels}
    assert len(indexed) == len(labels)
    ys, keep, mismatches = [], [], []
    ids = [r["id"] for r in rows]
    assert len(set(ids)) == len(ids) == len(manifest)
    for idx, (r, m) in enumerate(zip(rows, manifest, strict=True)):
        assert int(m["row"]) == idx and m["id"] == r["id"] and m["CIF_sha"] == r["CIF_sha"]
        assert m["fold"] == r["split"] and m["composition"] == r["composition"]
        p = indexed.get(r["id"])
        if (p is None or p["cohort"] != LABEL_COHORT
                or any(r[x] != p[y] for x, y in KEYS.items())):
            mismatches.append(dict(row=idx, id=r["id"], reason="identity_or_cohort"))
            continue
        y = np.asarray(p["prop"], dtype=np.float64)
        if y.shape != (2,) or not np.isfinite(y).all() or y[1] < 0:
            mismatches.append(dict(row=idx, id=r["id"], reason="invalid_property"))
            continue
        keep.append(idx)
        ys.append(y)
    assert keep == list(range(len(rows))), mismatches[:10]
    y = np.array(ys)
    folds = {f: np.array([i for i,r in enumerate(rows) if r["split"] == f])
             for f in ("Train", "Validation", "Calibration")}
    totals = {k: {rows[i]["composition"] for i in index} for k,index in folds.items()}
    assert not (totals["Train"] & totals["Validation"] or totals["Train"] & totals["Calibration"]
                or totals["Validation"] & totals["Calibration"])
    domain = json.loads((PMD / "domain.json").read_text())
    assert sha(PMD / "channels.npz") == domain["channel_sha"]
    assert all(folds[k].tolist() == v for k,v in domain["indices"].items())
    mean = y[folds["Train"]].mean(0)
    sd = y[folds["Train"]].std(0)
    assert (sd > 0).all()

    excluded = set()
    sources = {}
    old_csv = [OLD / "P184_independent_generation/P184_Discovery_Targets.csv",
               PMD / "panel_manifest.csv"]
    old_root = R.parent / "P190_P194_node_coverage_constrained_diffusion"
    old_csv.extend(sorted(p for p in old_root.rglob("*") if p.is_file() and
                          p.suffix == ".csv" and ("target" in p.name.lower() or "panel" in p.name.lower())))
    for file in old_csv:
        entries = csv.DictReader(file.open())
        compositions = {r.get("composition") for r in entries} - {None, ""}
        excluded.update(compositions)
        sources[str(file)] = dict(sha=sha(file), compositions=len(compositions))
    seen = set(excluded)
    panels = {}
    for key, fold, limit in (("validation", "Validation", 16), ("independent", "Calibration", 32)):
        panel = []
        for i in sorted(folds[fold].tolist(), key=lambda j: stable("p199 prereg v1", key, ids[j])):
            r = rows[i]
            if r["composition"] in seen:
                continue
            seen.add(r["composition"])
            panel.append(dict(row=i, id=r["id"], composition=r["composition"],
                              atoms=r["atoms"], e=float(y[i,0]), b=float(y[i,1]), CIF_sha=r["CIF_sha"]))
            if len(panel) == limit:
                break
        assert len(panel) == limit
        panels[key] = panel
    np.savez_compressed(D / "labels.npz", y=y, loc=mean, scale=sd, **folds)
    dump(D / "panels.json", panels)
    dump(D / "data_receipt.json", dict(
         accepted=len(keep), mismatches=mismatches, cohort=LABEL_COHORT, split={k:len(v) for k,v in folds.items()},
         checked_keys=["id", *KEYS], snapshot_sha=sha(SNAPSHOT), packed_graphs_sha=domain["channel_sha"],
         graph_manifest_sha=sha(OLD / "data/split_manifest.csv"),
         label_npz_sha=sha(D / "labels.npz"), panel_sha=sha(D / "panels.json"),
         mean=mean.tolist(), scale=sd.tolist(), excluded_targets=sources,
         support={f:dict(quantiles=np.quantile(y[index],[0,.01,.05,.5,.95,.99,1],axis=0).tolist(),
                         unique_compositions=len(totals[f])) for f,index in folds.items()}))
    print("certified",len(keep),"panels",{k:len(v) for k,v in panels.items()})


if __name__ == "__main__":
    prepare()
