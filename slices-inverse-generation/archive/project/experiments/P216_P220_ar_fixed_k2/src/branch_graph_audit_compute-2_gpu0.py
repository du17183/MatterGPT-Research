"""Descriptive E2 graph comparison for the locked discovery bank."""
import csv
import json
from collections import defaultdict
from itertools import combinations
from pathlib import Path
from periodic166 import parse
from voltage_graph import Graph, equivalent

ROOT = Path(__file__).resolve().parents[1]


def graph(row):
    if row["status"] != "ACCEPTED":
        return None
    _, symbols, edges, _ = parse(row["raw_slices"])
    return Graph.from_edges(symbols, edges)


def main():
    panel = ROOT / "data/discovery/raw.jsonl"
    lock = json.loads((ROOT / "manifests/strategy_lock.json").read_text())
    boundary = lock["boundary"]
    result = defaultdict(dict)
    with panel.open() as lines:
        for line in lines:
            row = json.loads(line)
            key = row["path_role"]
            result[row["target_id"]][key] = row, graph(row)
    records = []
    for target, pool in sorted(result.items()):
        variants = {"independent": ("C0", "I1", "I2")}
        for variant in ("same", "offset", "random"):
            variants[variant] = ("C0", f"{boundary}:{variant}:0", f"{boundary}:{variant}:1")
        for variant, roles in variants.items():
            for x,y in combinations(roles,2):
                (a,ga), (b,gb) = pool[x],pool[y]
                if ga is None or gb is None:
                    eq, maps, tests = "MISSING_GRAPH", 0, 0
                else:
                    p = equivalent(ga,gb)
                    eq,maps,tests = p.verdict,p.node_maps,p.candidates
                records.append(dict(target=target,proposal=variant,pair="branch_pair" if x!="C0" else "reference_pair",
                    first=x,second=y,first_stop=a["terminal"],second_stop=b["terminal"],
                    e2_verdict=eq,comp_match=(sorted(ga.symbols)==sorted(gb.symbols)
                    if ga is not None and gb is not None else None),node_maps=maps,tested_anchors=tests))
    out = ROOT / "P218_pilot_generation/P218_compute-2_gpu0_graph_pairs.csv"
    with out.open("x",newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=records[0])
        writer.writeheader()
        writer.writerows(records)

if __name__=="__main__":
    main()
