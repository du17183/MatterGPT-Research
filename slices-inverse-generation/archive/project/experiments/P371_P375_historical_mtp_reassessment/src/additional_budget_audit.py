"""Reconcile all P86 budget aliases and P89 equal-update endpoints with raw catalogues."""
from collections import defaultdict
from recompute_mtp import OUT, EX, locate, read, csvr, write, check_catalogue


def decode86():
    root = locate(86)
    refs = {panel: read(root / panel / "analysis/metrics.json") for panel in ("test", "c0")}
    native_requests = {}
    seen = {}
    result = []
    for row in csvr(root / "reports/P86_experiment_summary.csv"):
        panel = "c0" if row["budget"] == "c0" else "test"
        case = row["physical_case"]
        key = (panel, case)
        path = root / panel / f"analysis/rows_{case}.json"
        if key not in seen:
            stat = check_catalogue(path, int(row["n"]), refs[panel][case]["metrics"])
            ids = stat.pop("request_ids")
            native_requests.setdefault(panel, ids)
            assert native_requests[panel] == ids, key
            seen[key] = stat
        result.append(dict(budget=row["budget"], method=row["method"], panel=panel, case=case,
                           checkpoint_sha256=row["checkpoint_sha256"], source=str(path.relative_to(EX)),
                           status="PASS", **seen[key]))
    return result, len(seen)


def full89():
    root = locate(89)
    result = []
    for seed in (8901, 8902, 8903):
        directory = root / "runs" / str(seed)
        test = directory / "test"
        refs = read(test / "analysis/metrics.json")
        configs = read(test / "configs/cases.json")
        owners = read(directory / "manifests/test_owners.json")["full2000"]
        native_ids = None
        for method, case in owners.items():
            claim = read(test / "generation" / case / "done.json")
            path = test / f"analysis/rows_{case}.json"
            assert claim["weight_sha"] == configs[case]["sha256"]
            stat = check_catalogue(path, claim["count"], refs[case]["metrics"])
            ids = stat.pop("request_ids")
            native_ids = ids if native_ids is None else native_ids
            assert native_ids == ids
            result.append(dict(seed=seed, method=method, case=case, monitor_sha=configs[case]["sha256"],
                               source=str(path.relative_to(EX)), status="PASS", **stat))
    return result


if __name__ == "__main__":
    results, n = decode86()
    write(OUT / "evidence/p86_all_budget_recompute.csv", results)
    extra = full89()
    write(OUT / "evidence/p89_full2000_recompute.csv", extra)
    print(f"PASS: P86 {len(results)} summary rows from {n} raw physical decode cases, P89 {len(extra)} endpoint rows")
