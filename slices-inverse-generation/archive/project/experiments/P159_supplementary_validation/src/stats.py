"""Summarize completed P159-S evidence with fixed pair identities and analysis families."""
from collections import Counter
import re

import numpy as np

from analysis159 import BOOT, B, METRICS, paired_rows, qualified
from core159 import DATA, MAN, ROOT, P159, csv_rows, read, save, table, sha
from select111 import take

ANALYSIS = ROOT / "S7_final_decision"
TARGETS = {x["target_id"]: x for x in read(MAN / "fresh_screen.json")}
TRAIN_MODES = (
    ("E0", "E0", "archive"), ("E1", "E1", "same_exposure"), ("E1C", "E1", "same_compute"),
    ("E2", "E2", "same_exposure"), ("E3", "E2", "same_compute"), ("BW", "BW", "same_exposure"),
    ("BWC", "BW", "same_compute"), *[(f"A{i}", f"A{i}", "same_exposure") for i in range(1, 6)]
)
PAIR_TESTS = (
    ("E1C", "E2", "primary_equal_compute"), ("BWC", "E2", "primary_nearest_compression_equal_compute"),
    ("E1", "E2", "secondary_equal_exposure"), ("E1", "E3", "secondary_equal_compute_reverse"),
    ("BW", "E2", "secondary_nearest_compression_equal_exposure"), ("E0", "E2", "historical_arm"),
    *[("E2", f"A{i}", "field_ablation") for i in range(1, 6)]
)

def training():
    models = []
    curves = []
    for seed_dir in sorted((DATA / "training").iterdir()):
        for display, folder, mode in TRAIN_MODES:
            arm = seed_dir / folder
            if not (arm / "weights.json").is_file():
                continue
            weights = read(arm / "weights.json")
            row = weights[mode]
            assert sha(row["path"]) == row["sha256"]
            curve = list(csv_rows(arm / "curve.csv"))
            key = {
                "model_alias": display, "checkpoint_rule": mode, "best_validation_step": int(weights["best_validation"]["updates"]),
                "best_validation_nll": weights["best_validation"]["validation_sequence_nll"],
            }
            models.append({**key, **row})
            if mode == "same_exposure":
                curves.extend(curve)
    archive = read(P159 / "manifests/frozen_baselines.json")["B1"]
    models.append({"model_alias": "E0", "checkpoint_rule": "archive", **archive})
    table(ANALYSIS / "Training_Checkpoints.csv", models)
    table(ANALYSIS / "Training_Curves.csv", curves)
    return models

def stage_evidence(stage, arm, data=DATA):
    base = data / stage
    raw = [x for x in read(base / "generated.json") if x["policy"] == arm]
    endpoint = read(base / "evaluation/work/endpoint_records.json")
    assert {x["row_id"] for x in endpoint} == {x["record_id"] for x in raw}
    raw_ids = {x["record_id"]: x for x in raw}
    pairs = {(r["request_id"], r["tape_sha256"], r["target_id"]) for r in raw}
    assert len(pairs) == len(raw_ids) == len(raw)
    per = {(r["target"], r["selection"]): dict(r)
           for r in csv_rows(base / "per_target_metrics.csv") if r["arm"] == arm and r["selection"] in ("RAW", "D4")}
    selected_ids = set()
    for pool in read(base / "pools.json"):
        assert pool["policy"] == arm and len(pool["rows"]) == 8
        rows = pool["rows"]
        assert all(raw_ids[r["id"]]["target_id"] == pool["target_id"] for r in rows)
        selected_ids.update(r["id"] for r in rows)
        d4, _ = take(rows, pool["distance"], "D4", 3, pool["seed"], pool["target_id"])
        assert len(d4) == 3
        for mode, chosen in (("D4", [rows[i] for i in d4]), ("RAW", rows)):
            r = per[pool["target_id"], mode]
            n = sum(bool(x["valid"]) for x in chosen)
            assert int(r["slots"]) == len(chosen) and n == round(float(r["valid"]) * len(chosen))
            r.update(qualified_unique_count=len({x["e3"] for x in chosen if qualified(x)}),
                     valid_unique_count=len({x["e3"] for x in chosen if x["valid"]}),
                     valid_count=n, attempt_count=len(chosen))
    assert selected_ids == set(raw_ids) and len(per) * 4 == len(raw)
    terminals = Counter(r["terminal"] for r in raw)
    return per, pairs, terminals, Counter(r["geometry"]["status"] for r in endpoint)

def reproducible_intervals(x, y, tests=1, margin=None, measure="absolute", strata=None):
    if strata is None:
        return paired_rows(x, y, tests, margin, measure)
    a = np.asarray(x, dtype=float)
    b = np.asarray(y, dtype=float)
    result = paired_rows(x, y, tests, margin, measure)
    rng = np.random.default_rng(BOOT)
    draw = np.concatenate([rng.choice(indices, (B, len(indices)), replace=True) for indices in strata], axis=1)
    aa, bb = a[draw].mean(1), b[draw].mean(1)
    q = [.025, .975, .05 / (2 * tests), 1 - .05 / (2 * tests)]
    keys = ["ci95_low", "ci95_high", "simultaneous_low", "simultaneous_high"]
    result.update(zip(keys, np.quantile(bb - aa, q)))
    result.update(zip(["relative_" + k for k in keys],
                      [None] * 4 if (aa == 0).any() else np.quantile((bb - aa) / aa, q)))
    if margin is not None:
        prefix = "relative_" if measure == "relative" else ""
        lb = result[prefix + "simultaneous_low"]
        ub = result[prefix + "simultaneous_high"]
        result["noninferiority"] = lb is not None and lb >= margin
        result["established_inferior"] = ub is not None and ub < margin
    return result

def stages():
    source = {}
    quality = []
    per_target = []
    failures = []
    comparisons = []
    intervals = []
    timing = []
    for path in sorted(DATA.glob("*_*")):
        match = re.fullmatch(r"(screen(15950[12])|dev)_([A-Z0-9]+)", path.name)
        if not match or not (path / "per_target_metrics.csv").is_file():
            continue
        scope, _, arm = match.groups()
        per, pairs, terminals, reasons = stage_evidence(path.name, arm)
        tim=path / (arm+"_timing.csv")
        if tim.is_file():
            elapsed=list(csv_rows(tim))
            assert len(elapsed)*8==len(pairs)
            use=(
                "wall_s","prefill_steps","suffix_steps","prefill_dense_rows","suffix_dense_rows","raw_postprompt",
                "used_backbone_units","event_edges_started","event_edges_accepted","field_second_rows","field_image_rows",
                "field_lookup_sample_sync_s","C2_lookup_expand_support_s","explicit_token_expand_s","tape_sampling_s",
                "C2_commit_first_or_BPE_span_s","resource_guard_s",
            )
            sums={k:sum(float(x[k]) for x in elapsed if x.get(k) not in (None,"")) for k in use}
            n_events=sums["event_edges_started"]
            timing.append(dict(scope=scope,arm=arm,groups=len(elapsed),requests=len(pairs),
                strict_complete_rate=terminals.get("EOS_FINISHED",0)/len(pairs),
                joint_accepted_of_started=sums["event_edges_accepted"]/n_events if n_events else None,**sums))
        source[scope, arm] = (per, pairs)
        for category, counts in (("sequence_terminal", terminals), ("p96_outcome", reasons)):
            failures.extend(dict(scope=scope, arm=arm, category=category, reason=reason, n=n)
                            for reason, n in sorted(counts.items()))
        for mode in ("RAW", "D4"):
            use = [r for (_, sel), r in per.items() if sel == mode]
            per_target.extend({"scope": scope, **r} for r in use)
            metrics = ("valid", "parsed", "native", "relax", "eform_hit", "gap_hit", "joint", "unique_ratio", "geometry",
                       "nearest", "eform_error_mean", "gap_error_mean", "eform_error_rmse", "gap_error_rmse",
                       "joint_hit_if_valid", "qualified_unique_count", "valid_unique_count")
            vals = {key: [float(r[key]) for r in use if r.get(key) not in (None, "")] for key in metrics}
            quality.append(dict(scope=scope, arm=arm, mode=mode, composition_groups=len(use),
                attempted=sum(r["attempt_count"] for r in use), valid_count=sum(r["valid_count"] for r in use),
                total_qualified_group_unique=sum(r["qualified_unique_count"] for r in use),
                **{k: np.mean(v) if v else None for k, v in vals.items()},
                **{f"{k}_n_groups": len(v) for k, v in vals.items()}))
    for scope in sorted({s for s, _ in source}):
        for control, event, contrast in PAIR_TESTS:
            if (scope, control) not in source or (scope, event) not in source:
                continue
            a, pa = source[scope, control]
            b, pb = source[scope, event]
            assert pa == pb and a.keys() == b.keys()
            groups = sorted(k for (k, sel) in a if sel == "D4")
            assert len(groups) == len({a[k, "D4"]["composition"] for k in groups})
            strata = None
            if scope != "dev":
                labels = [(TARGETS[k]["size_stratum"], TARGETS[k]["property_stratum"]) for k in groups]
                strata = [np.flatnonzero([label == z for label in labels]) for z in sorted(set(labels))]
            tests = 14 if contrast.startswith("primary") else 7
            for mode, metric in (*METRICS, ("D4", "qualified_unique_count"), ("D4", "valid_unique_count")):
                support = np.array([float(a[k, mode][metric]) for k in groups])
                candidate = np.array([float(b[k, mode][metric]) for k in groups])
                margin = (-.05 if metric == "geometry" else -.02) if (mode, metric) in METRICS else None
                row = dict(scope=scope, control=control, event=event, contrast=contrast, selection=mode, metric=metric,
                    sieve="composition-stratified paired bootstrap" if strata is not None else "paired development bootstrap",
                    **reproducible_intervals(support, candidate, tests, margin,
                                              "relative" if metric == "geometry" else "absolute", strata))
                comparisons.append(row)
                if contrast.startswith("primary") and margin is not None:
                    intervals.append(row)
    for name, rows in (("Paired_Quality.csv", comparisons), ("Per_Target_Quality.csv", per_target),
                       ("Arm_Quality.csv", quality), ("Terminal_Counts.csv", failures)):
        table(ANALYSIS / name, rows or [{"status": "NO_OBSERVED_ROWS"}])
    table(ROOT / "P159S_Quality_Noninferiority_Results.csv", intervals or [{"status": "NOT_EVALUATED"}])
    table(ROOT / "S3_event_field_ablation/Free_Generation_Event_Cost.csv", timing or [{"status": "NOT_EVALUATED"}])
    return quality, comparisons

def performance():
    perf = ROOT / "S4_h20_inference" / "P159S4_H20_Timing_Raw.csv"
    s5 = []
    for out in sorted(DATA.glob("e2e*")):
        hot_cold = out / "system_cold_hot_receipt.json"
        cold = out / "system_cold_receipt.json"
        if hot_cold.is_file():
            rec = read(hot_cold)
            if cold.is_file():
                assert rec["cold"] == read(cold)
            s5.extend([rec["cold"],rec["hot"]])
        elif cold.is_file():
            s5.append(read(cold))
    groups = []
    contrasts = []
    sensitivity = []
    for mode in sorted({r["mode"] for r in s5}):
        requested = [r for r in s5 if r["mode"] == mode]
        for arm in sorted({r["arm"] for r in requested}):
            r = [t for t in requested if t["arm"] == arm]
            wall = sum(t["wall"] for t in r)
            valid = sum(t["valid_unique"] for t in r)
            qual = sum(t["qualified"] for t in r)
            elapsed=np.array([t["wall"] for t in r])
            rate=np.array([60*t["qualified"]/t["wall"] for t in r])
            groups.append(dict(mode=mode, arm=arm, blocks=len(r), requests=sum(t["requests"] for t in r),
                selected_valid_unique_sum=valid, qualified_unique_sum=qual, measured_wall_s=wall,
                valid_unique_min=60*valid/wall, qualified_unique_min=60*qual/wall,
                block_wall_mean=elapsed.mean(),block_wall_median=np.median(elapsed),block_wall_p95=np.quantile(elapsed,.95),
                block_wall_sd=elapsed.std(ddof=1) if len(r)>1 else None,
                block_qualified_mean=rate.mean(),block_qualified_median=np.median(rate),block_qualified_p95=np.quantile(rate,.95),
                block_qualified_sd=rate.std(ddof=1) if len(r)>1 else None))
        for base in ("E1C", "BWC"):
            a = {r["block"]: r for r in requested if r["arm"] == base}
            b = {r["block"]: r for r in requested if r["arm"] == "E2"}
            overlap = sorted(a.keys() & b.keys())
            if len(overlap) < 3:
                continue
            ix = np.random.default_rng(BOOT).integers(0, len(overlap), (B, len(overlap)))
            def measure(rows):
                wall = np.array([rows[i]["wall"] for i in overlap])
                qual = np.array([rows[i]["qualified"] for i in overlap])
                return 60 * qual.sum() / wall.sum(), 60 * qual[ix].sum(1) / wall[ix].sum(1), wall.mean()
            av, ai, aw = measure(a)
            bv, bi, bw = measure(b)
            d = np.quantile(bi - ai, [.025, .975])
            rr = np.quantile((bi - ai) / ai, [.025, .975]) if np.all(ai > 0) else (None, None)
            contrasts.append(dict(mode=mode, baseline=base, periodic="E2", paired_blocks=len(overlap), difference_per_min=bv-av,
                relative=bv/av-1 if av else None, low95=d[0], high95=d[1], relative_low95=rr[0], relative_high95=rr[1],
                base_wall_mean=aw, event_wall_mean=bw))
            if len(overlap)==5:
                for omit in overlap:
                    ids=[i for i in overlap if i!=omit]
                    ta=sum(a[i]["wall"] for i in ids); tb=sum(b[i]["wall"] for i in ids)
                    ga=60*sum(a[i]["qualified"] for i in ids)/ta; gb=60*sum(b[i]["qualified"] for i in ids)/tb
                    sensitivity.append(dict(mode=mode,baseline=base,omitted_block=omit,paired_blocks=len(ids),
                                            throughput_difference=gb-ga,throughput_relative=gb/ga-1 if ga else None,
                                            elapsed_relative=tb/ta-1))
    table(ROOT / "P159S_End_to_End_Timing.csv", s5 or [{"status": "NOT_EVALUATED"}])
    table(ROOT / "P159S_Qualified_Unique_Throughput.csv", groups or [{"status": "NOT_EVALUATED"}])
    table(ANALYSIS / "Paired_Throughput.csv", contrasts or [{"status": "NOT_EVALUATED"}])
    table(ANALYSIS / "Paired_Throughput_Leave_One_Block_Out.csv", sensitivity or [{"status": "NOT_EVALUATED"}])
    perf_delta = []
    if perf.is_file():
        rows = list(csv_rows(perf))
        for ref in ("E1C", "BWC"):
            for b in (1, 4, 8, 16):
                for mode in sorted({r["compact"] for r in rows}):
                    pp = {}
                    for arm in (ref, "E2"):
                        rr = [x for x in rows if x["arm"] == arm and int(x["batch"]) == b and x["compact"] == mode]
                        pp[arm] = {(int(x["trial"]), x["target"]): x for x in rr}
                    assert pp[ref].keys() == pp["E2"].keys() and len(pp[ref]) == 40
                    for metric in ("wall_s", "suffix_steps", "raw_postprompt"):
                        aa = [sum(float(x[metric]) for (j, _), x in pp[ref].items() if j == trial) for trial in range(5)]
                        bb = [sum(float(x[metric]) for (j, _), x in pp["E2"].items() if j == trial) for trial in range(5)]
                        perf_delta.append(dict(reference=ref, event="E2", batch=b, compact=mode, metric=metric,
                                               **paired_rows(aa, bb, 1)))
    cache=perf.with_name("S4_Support_Cache_Sensitivity.csv")
    c_delta=[]
    if cache.is_file():
        rows=list(csv_rows(cache))
        for ref in ("E1C","BWC"):
            for mode in ("cold_support","hot_exact_support"):
                a=[r for r in rows if r["support_state"]==mode and r["arm"]==ref]
                b=[r for r in rows if r["support_state"]==mode and r["arm"]=="E2"]
                assert len(a)==len(b)==40
                assert {(r["trial"],r["target"]) for r in a}=={(r["trial"],r["target"]) for r in b}
                for metric in ("wall_s","C2_lookup_expand_support_s","suffix_steps","raw_postprompt"):
                    aa=[sum(float(r.get(metric) or 0) for r in a if r["trial"]==str(t)) for t in range(5)]
                    bb=[sum(float(r.get(metric) or 0) for r in b if r["trial"]==str(t)) for t in range(5)]
                    c_delta.append(dict(reference=ref,event="E2",support_state=mode,metric=metric,**paired_rows(aa,bb,1)))
    table(ANALYSIS / "Paired_H20_Trials.csv", perf_delta or [{"status": "NOT_EVALUATED"}])
    table(ANALYSIS / "Paired_H20_Cache_Sensitivity.csv", c_delta or [{"status": "NOT_EVALUATED"}])
    return groups, contrasts, perf_delta

if __name__ == "__main__":
    training()
    stages()
    performance()
