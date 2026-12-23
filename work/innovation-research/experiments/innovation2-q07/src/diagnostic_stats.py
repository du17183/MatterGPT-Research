"""Measure online-observable prefix signals and E3 context effects in archived Q01."""
from collections import Counter, defaultdict
from itertools import combinations, product
import json
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
Q01 = ROOT.parent / "innovation2-q01-oracle"


def read(path):
    return json.loads(path.read_bytes())


def average_rank(left, right):
    if not left or not right:
        return None
    return mean((x > y) + .5 * (x == y) for x, y in product(left, right))


def early_metrics(rows, feature, label):
    scores = []
    units = 0
    for target in rows:
        positive = [feature(r) for r in target if label(r) is True and feature(r) is not None]
        negative = [feature(r) for r in target if label(r) is False and feature(r) is not None]
        scored = average_rank(positive, negative)
        if scored is not None:
            units += 1
            scores.append(scored)
    return dict(compositions=units, grouped_auc=mean(scores) if scores else None)


def main():
    diagnosis = read(ROOT / "raw/attribution.json")
    oracle = read(Q01 / "raw/oracle-audit.json")
    matching = Counter()
    context_by_target = {}
    for target, discovered in zip(oracle["targets"], diagnosis["targets"], strict=True):
        assert target["target"] == discovered["target"]
        contexts = defaultdict(set)
        changed_yield = 0
        for triple in target["combinations"]:
            path = Q01 / triple["path"] / "pools.json"
            if not path.exists():
                continue
            outputs = read(path)[0]["rows"]
            order = triple["order"]
            for a, b in combinations(range(3), 2):
                left, right = outputs[a], outputs[b]
                if left["valid"] and right["valid"]:
                    key = tuple(sorted((order[a], order[b])))
                    contexts[key].add(left["e3"] == right["e3"])
            changed_yield += triple["unique"] != target["selected"]["A3"]["unique"]
        counter = Counter()
        for pair in discovered["pairs"]:
            labels = contexts[(pair["i"], pair["j"])]
            direct = pair["final_pair_match"]
            if direct is None:
                assert not labels
            else:
                assert labels
                counter["observed_pairs"] += 1
                counter["changing_label_with_third"] += len(labels) > 1
                counter["deviates_from_direct_pair"] += any(value != direct for value in labels)
        matching.update(counter)
        context_by_target[target["target"]] = dict(counter, subset_yield_changes_from_a3=changed_yield)
    candidate_pool = [t["candidates"] for t in diagnosis["targets"]]
    pair_pool = [t["pairs"] for t in diagnosis["targets"]]
    failure = lambda row: not row["valid"]
    support_mean = lambda row: mean(row["c2_legal_width"][:12]) if len(row["c2_legal_width"]) >= 12 else None
    partial_components = lambda row: row["components_after_four_edges"]
    fail_signals = {
        "after_four_edges_more_components": early_metrics(candidate_pool, partial_components, failure),
        "first_twelve_wider_c2_support": early_metrics(candidate_pool, support_mean, failure),
    }
    same = lambda row: row["final_pair_match"]
    duplicate_signals = {
        "same_first12": early_metrics(pair_pool, lambda x: int(x["same_first12"]), same),
        "first_four_edge_prefix": early_metrics(pair_pool, lambda x: min(x["ordered_edge_prefix"], 4), same),
    }
    cap_pairs = [r for t in diagnosis["targets"] if t["ceiling"] < 3 for r in t["pairs"] if r["final_pair_match"] is True]
    data = dict(conditional_property_miss_not_geometry_failure=True,
                all_prompt_exact=sum(x["forced_prompt_matches"] for group in candidate_pool for x in group),
                raw_elements_match=sum(x["raw_element_set_matches"] for group in candidate_pool for x in group),
                computed_early_failure_signals=fail_signals, computed_early_duplicate_signals=duplicate_signals,
                true_entropy="UNKNOWN / not persisted", actual_sampling_support="UNKNOWN / not persisted",
                context_summary=matching, context_by_target=context_by_target,
                capped_pool_duplicate_pairs=len(cap_pairs),
                capped_pool_canonical_matches=sum(x["canonical_graph_equal"] for x in cap_pairs),
                capped_pool_new_matches_at_final=sum(x["before_relax_match"] is False for x in cap_pairs))
    (ROOT / "raw/diagnostic-stats.json").write_text(json.dumps(data, indent=2) + "\n")
    print(json.dumps({k: v for k, v in data.items() if k != "context_by_target"}, indent=2))


if __name__ == "__main__":
    main()
