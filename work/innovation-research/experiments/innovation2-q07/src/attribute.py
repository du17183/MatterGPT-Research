"""Attribute archived Q01 misses without changing any acceptance or matching thresholds."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from difflib import SequenceMatcher
from itertools import combinations
import json
from pathlib import Path
from statistics import mean, median
import sys

import networkx as nx
from pymatgen.core import Structure

ROOT = Path(__file__).resolve().parents[1]
EXPERIMENTS = ROOT.parent
Q01 = EXPERIMENTS / "innovation2-q01-oracle"
REF = ROOT.parents[3] / "slices-inverse-generation"
REFERENCE = REF / "archive/project/experiments/P65_evaluation_reliability_audit/src"
sys.path[:0] = [str(REFERENCE), str(EXPERIMENTS / "innovation2-routing-ablation/src"),
                str(EXPERIMENTS / "innovation2-routing-diverse-select/src")]
from canonical_voltage import canonical
from check_c2 import Grammar, Masks, Prefix, snapshot
from pool_selection import structure
from reference65 import matcher, pair


def read(path):
    return json.loads(path.read_bytes())


def save(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


def prefix_size(a, b):
    return next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))


def graph_of(species, edges):
    graph = nx.MultiGraph()
    graph.add_nodes_from((i, {"element": el}) for i, el in enumerate(species))
    graph.add_edges_from((u, v) for u, v, _ in edges)
    return graph


def jaccard(a, b):
    all_edges = sum((a | b).values())
    return sum((a & b).values()) / all_edges if all_edges else None


def bucket(outcome, details):
    if outcome == "PARAMETERIZED_FAMILY":
        if details["components"] > 1:
            return "PARAMETERIZED_DISCONNECTED"
        if details["rank"] < 3:
            return "PARAMETERIZED_RANK_UNDER3"
    return outcome


def inspect_target(payload):
    index, audit = payload
    folder = Q01 / "raw" / f"block-{audit['block']}" / f"pool_{index:03d}"
    rows = read(folder / "queue.json")
    endpoint = read(folder / "evaluation/work/endpoint_records.json")
    published = folder / "pools.json"
    pool = read(published)[0] if published.exists() else None
    metric_rows = pool["rows"] if pool else [{}] * 6
    g = Grammar(read(snapshot)["stoi"])
    mask = Masks(g)
    m = matcher()
    free, graphs, normals, pair_graphs, stage = [], [], [], [], []
    candidate, final, before = [], [], []

    def structural_pair(a, b):
        if a is None or b is None:
            return None, None
        same, asymmetric = pair(m, a, b)
        return bool(same), bool(asymmetric)

    for i, (row, end, value) in enumerate(zip(rows, endpoint, metric_rows, strict=True)):
        trace = row["slices"].split()
        prompt = end["prompt"]
        assert prompt == trace[:len(prompt)]
        free.append(trace[len(prompt):])
        cut = len(prompt) - 1
        species = end["atom_symbols"]
        tail = trace[cut:]
        token_edges = [tuple(tail[j:j + 3]) for j in range(0, len(tail), 3)]
        cert, components, rank = structure(trace)
        edges = cert[1] if components else ()
        graph = graph_of(species, edges) if components else None
        graphs.append(cert if components else None)
        normals.append(canonical(cert) if components else None)
        pair_graphs.append(graph)
        stages = []
        growing = graph_of(species, ())
        for left, right, _ in token_edges:
            growing.add_edge(int(left), int(right))
            stages.append(nx.number_connected_components(growing))
        stage.append(token_edges)
        state = Prefix(g)
        widths = []
        for pos, word in enumerate(trace, 1):
            if pos > len(prompt):
                widths.append(len(mask.allowed_ids(state, 416 - pos)))
            state.append(word)
        draw = folder / f"draw-{i:03d}"
        receipt = read(draw / "receipt.json")
        result = receipt.get("result", {})
        diagnostics = result.get("diagnostics", {})
        geometry = end["geometry"]
        middle = draw / "before_relax.json"
        final_structure = Structure.from_dict(read(Path(geometry["structure_json"]))) if geometry["valid"] else None
        final.append(final_structure)
        before.append(Structure.from_dict(read(middle)) if middle.exists() else None)
        valid = bool(value.get("valid"))
        spacing = diagnostics.get("geometry", {})
        detail = dict(request=row["request_id"], draw=i, checkpoint=row["seed"],
                      terminal=row["status"], native=row["native_parse"],
                      outcome=audit["outcomes"][i], valid=valid,
                      match_composition=value.get("composition_match"),
                      condition_joint=value.get("joint"), token_count=len(free[i]),
                      edges=len(token_edges), components=components, rank=rank,
                      components_after_four_edges=stages[3] if len(stages) > 3 else None,
                      components_half=stages[(len(stages) - 1) // 2] if stages else None,
                      edge_first_connected=next((j for j, c in enumerate(stages, 1) if c == 1), None),
                      component_trace=stages, c2_legal_width=widths,
                      species=species,
                      raw_element_set_matches=set(species) == set(row["target_composition"].split()),
                      forced_prompt_matches=True,
                      e3=value.get("e3"), b3_service_s=audit["service_s"][i],
                      legacy_error=diagnostics.get("legacy_error"), geometry_diagnostics=spacing,
                      prop_failure_is_not_rejection=valid and not value.get("joint"),
                      before_relax_available=middle.is_file(),
                      topology_bucket=None)
        detail["topology_bucket"] = bucket(detail["outcome"], detail)
        candidate.append(detail)
    pairs = []
    for i, j in combinations(range(6), 2):
        both_graphs = graphs[i] is not None and graphs[j] is not None
        matched, asymmetric = structural_pair(final[i], final[j]) if candidate[i]["valid"] and candidate[j]["valid"] else (None, None)
        initial, initial_asym = structural_pair(before[i], before[j]) if matched else (None, None)
        iso = nx.is_isomorphic(pair_graphs[i], pair_graphs[j],
                              node_match=lambda a, b: a["element"] == b["element"]) if both_graphs else None
        left, right = free[i], free[j]
        pairs.append(dict(i=i, j=j, exact_sequence=left == right,
                          free_prefix_tokens=prefix_size(left, right),
                          same_first12=len(left) >= 12 and len(right) >= 12 and left[:12] == right[:12],
                          free_token_similarity=SequenceMatcher(None, left, right, autojunk=False).ratio(),
                          ordered_edge_prefix=prefix_size(stage[i], stage[j]),
                          strict_graph_equal=graphs[i] == graphs[j] if both_graphs else None,
                          canonical_graph_equal=normals[i] == normals[j] if both_graphs else None,
                          graph_jaccard=jaccard(Counter(normals[i][1]), Counter(normals[j][1])) if both_graphs else None,
                          unlabeled_offset_quotient_isomorphic=iso,
                          final_pair_match=matched, match_asymmetric=asymmetric,
                          before_relax_match=initial, before_relax_asymmetric=initial_asym,
                          final_fingerprint_distance=pool["distance"][i][j] if matched is not None else None))
    counts = Counter()
    for prefix_length in (3, 6, 12, 24, 36):
        counts[str(prefix_length)] = len({tuple(tokens[:prefix_length]) for tokens in free})
    reasonable = sum(x["valid"] for x in candidate)
    best = audit["selected"]["A6"]["unique"]
    now = audit["selected"]["A3"]["unique"]
    assert reasonable >= best >= now
    assert len(audit["combinations"]) == 20
    combo_map = {tuple(sorted(x["order"])): x for x in audit["combinations"]}
    effects = []
    for i, j in combinations(range(6), 2):
        trios = [x for key, x in combo_map.items() if i in key and j in key]
        effects.append(dict(i=i, j=j, max_unique=max(x["unique"] for x in trios),
                            range_unique=max(x["unique"] for x in trios)-min(x["unique"] for x in trios)))
    return dict(target=audit["target"], block=audit["block"], composition=endpoint[0]["composition"],
                candidates=candidate, pairs=pairs, prefix_diversity=counts, reasonable=reasonable,
                ceiling=best, a3=now, a3_order=audit["selected"]["A3"]["order"],
                oracle_order=audit["selected"]["A6"]["order"],
                shortage=max(0, 3-reasonable), duplicate_shortage=min(3, reasonable)-best,
                combo_unique_histogram=Counter(row["unique"] for row in combo_map.values()),
                pair_contexts=effects)


def sample_stats(rows, variable):
    values = [d[variable] for d in rows if d[variable] is not None]
    return dict(n=len(values), median=median(values) if values else None,
                mean=mean(values) if values else None)


def main():
    data = read(Q01 / "raw/oracle-audit.json")
    offsets = Counter()
    units = []
    for target in data["targets"]:
        block = target["block"]
        units.append((offsets[block], target))
        offsets[block] += 1
    with ProcessPoolExecutor(max_workers=8) as workers:
        targets = list(workers.map(inspect_target, units))
    candidates = [x for t in targets for x in t["candidates"]]
    pairs = [x for t in targets for x in t["pairs"]]
    final_pairs = [x for x in pairs if x["final_pair_match"] is not None]
    duplicated = [x for x in final_pairs if x["final_pair_match"]]
    different = [x for x in final_pairs if not x["final_pair_match"]]
    caps = [t for t in targets if t["ceiling"] < 3]
    assert (len(candidates), len(pairs), len(caps)) == (384, 960, 17)
    summary = dict(
        candidates=len(candidates), pairs=len(pairs), capped=len(caps),
        outcomes=Counter(x["outcome"] for x in candidates),
        topology_outcomes={group: Counter(x["topology_bucket"] for x in candidates if label(x))
                           for group, label in {
                               "qualified": lambda x: x["components"] == 1 and x["rank"] == 3,
                               "disconnected": lambda x: x["components"] > 1,
                               "rank_deficient_connected": lambda x: x["components"] == 1 and x["rank"] < 3,
                               "parse_unavailable": lambda x: x["components"] == 0}.items()},
        loss_slots=dict(candidate_shortage=sum(t["shortage"] for t in targets),
                        duplicate_shortage=sum(t["duplicate_shortage"] for t in targets),
                        router=sum(t["ceiling"]-t["a3"] for t in targets)),
        capped_outcomes=Counter(x["topology_bucket"] for t in caps for x in t["candidates"]),
        full_pool_repeat_surplus=sum(t["reasonable"] for t in targets)-sum(
            read(f)[0]["pool_e3"] for f in (Q01 / "raw").glob("block-?/pool_*/pools.json")),
        all_pair_structure_labels=dict(duplicate=len(duplicated), distinct=len(different),
                                      unknown=len(pairs)-len(final_pairs),
                                      asymmetric=sum(bool(x["match_asymmetric"]) for x in final_pairs)),
        pair_signatures={group: dict(n=len(values), **{key: sum(bool(x[key]) for x in values) for key in (
            "exact_sequence", "same_first12", "strict_graph_equal", "canonical_graph_equal",
            "unlabeled_offset_quotient_isomorphic")},
            **{key: sample_stats(values, key) for key in ("free_prefix_tokens", "free_token_similarity",
                                                         "graph_jaccard", "final_fingerprint_distance")})
            for group, values in (("all", pairs), ("same_3d", duplicated), ("different_3d", different))},
        duplicates_before_relax=Counter(str(x["before_relax_match"]) for x in duplicated),
        pre_check_asymmetry=sum(bool(x["before_relax_asymmetric"]) for x in duplicated),
        coarse_graph_bins={f"{lo}-{hi}": [sum(lo <= x["graph_jaccard"] < hi for x in values
                                             if x["graph_jaccard"] is not None) for values in (duplicated, different)]
                           for lo, hi in ((0., .25), (.25, .5), (.5, .75), (.75, .9), (.9, 1.0001))},
        feature_by_outcome={tag: {key: sample_stats(rows, key) for key in ("token_count", "edges",
                                "components_after_four_edges", "components_half", "edge_first_connected")}
                            for tag, rows in (("reasonable", [x for x in candidates if x["valid"]]),
                                              ("failed", [x for x in candidates if not x["valid"]]))},
        conditioning_failures=sum(x["prop_failure_is_not_rejection"] for x in candidates),
        final_composition_mismatch=sum(x["match_composition"] is False for x in candidates),
        entropy_and_probabilities="UNKNOWN_NOT_LOGGED",
        true_model_branch_count="UNKNOWN_NOT_LOGGED",
    )
    assert sum(summary["loss_slots"].values()) == 192-data["totals"]["A3"]["unique"]
    summary["examples_connectivity"] = Counter(
        (x["components"] > 1 and "disconnected" or "connected_or_unavailable")
        for x in candidates if not x["valid"])
    save(ROOT / "raw/attribution.json", dict(summary=summary, targets=targets))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
