"""Loosen timing, anchor, and slot restrictions on the logged marked prefixes."""
from collections import Counter, defaultdict
from itertools import combinations
import os

import torch

from ceiling_cpu import scan
from risk import ROOT
from targeting import coarse, complete_key, partition
from upper import Grammar, Masks, load_cpu, observation_records, q01, q07, read, save, snapshot, upper


def any_neighboring_fork(cut, lanes):
    coarse_groups = defaultdict(list)
    for lane in lanes:
        graph, pending = partition(lane, lane["original"])
        coarse_groups[coarse(cut, graph, pending)].append(lane)
    if all(len(group) == 1 for group in coarse_groups.values()):
        return []

    groups = defaultdict(list)
    for lane in lanes:
        groups[complete_key(cut, lane, lane["original"])].append(lane)
    choices = defaultdict(dict)
    destinations = {}
    for group in groups.values():
        if len(group) == 1:
            continue
        for lane in group:
            # Include any single-slot repair, even of the fixed anchor from the primary policy.
            slot = lane["slot"]
            for word, mass in lane["support"]:
                if word == lane["original"]:
                    continue
                key = complete_key(cut, lane, word)
                if key in groups:
                    continue
                dest = destinations.setdefault(key, len(destinations))
                prior = choices[slot].get(dest)
                if prior is None or (mass, word) > (prior["mass"], prior["assigned"]):
                    choices[slot][dest] = dict(slot=slot, assigned=word, mass=mass,
                        destination=dest, siblings=[v["slot"] for v in group])
    return [option for by_dest in choices.values() for option in by_dest.values()]


def feasible(site):
    changes = site["changes"]
    pairs = [(a,b) for a,b in combinations(changes,2)
             if a["slot"] != b["slot"] and a["destination"] != b["destination"]
             and (len(a["siblings"])>2 or b["slot"] not in a["siblings"])]
    return [(option,) for option in changes] + pairs


def priority(pick):
    return len(pick), sum(v["mass"] for v in pick), tuple((-v["slot"], v["assigned"]) for v in pick)


def simultaneous(rows, base, valid, pairs):
    if not rows:
        return base, base
    first_options = feasible(rows[0])
    first = max(first_options, key=priority)
    first_ceiling = upper(base, valid, pairs, [v["slot"] for v in first])
    best_site = max(upper(base, valid, pairs, [v["slot"] for v in pick])
                    for site in rows for pick in feasible(site))
    return first_ceiling, max(first_ceiling, best_site)


def twice_forward():
    spent = set()

    def choose(cut, lanes):
        remaining = 2 - len(spent)
        if remaining == 0:
            return []
        options = any_neighboring_fork(cut, [r for r in lanes if r["slot"] not in spent])
        selected = max((v for v in feasible(dict(changes=options)) if len(v) <= remaining),
                       key=priority, default=())
        spent.update(v["slot"] for v in selected)
        return list(selected)

    return choose


def main():
    assert os.environ.get("CUDA_VISIBLE_DEVICES") == ""
    torch.set_num_threads(8)
    torch.set_num_interop_threads(1)
    grammar = Grammar(read(snapshot)["stoi"])
    mask = Masks(grammar)
    audit = read(ROOT / "raw/risk-audit.json")
    expected = read(ROOT / "raw/targeted-bound.json")["panels"]
    risk = {(name, r["target"]): r for name, data in audit.items() for r in data["targets"]}
    checkpoints = defaultdict(list)
    for panel in [*q01(), *q07("pilot"), *q07("holdout")]:
        label = risk[panel.name, panel.target["structure_group"]]
        if label["underfilled"] and label["signal"]:
            checkpoints[panel.rows[0]["seed"]].append(panel)

    sums = {name: Counter(oracle=data["summary"]["oracle"], marked_underfilled=0,
                          gained=0, checked=0, ambiguous=0, gained_allowing_ambiguity=0,
                          flexible_first_full=0, flexible_best_full=0, two_lanes_forward=0)
            for name, data in expected.items()}
    records = defaultdict(list)
    for seed, panels in sorted(checkpoints.items()):
        setup = load_cpu(seed)
        for start in range(0, len(panels), 3):
            batch = panels[start:start + 3]
            rows = scan(setup, batch, grammar, mask, selector=any_neighboring_fork,
                        audit_edge=138, verify_eos=True)
            sequenced = scan(setup, batch, grammar, mask, selector_factory=twice_forward,
                             audit_edge=138, verify_eos=True)
            for panel, row, sequence in zip(batch, rows, sequenced, strict=True):
                valid, pairs, results, _ = observation_records(panel)
                base = max(results.values())
                witnesses = {}
                for site in row["sites"]:
                    for v in site["changes"]:
                        witnesses.setdefault(v["slot"], dict(edge=site["edge"], position=site["position"], **v))
                value = upper(base, valid, pairs, witnesses)
                first, best = simultaneous(row["sites"], base, valid, pairs)
                forward = upper(base, valid, pairs,
                    {v["slot"] for site in sequence["sites"] for v in site["changes"]})
                record = dict(target=row["target"], oracle=base, ceiling=value,
                              earliest_witnesses=list(witnesses.values()), ambiguous=row["uncertain"],
                              flexible_first_full=first, flexible_best_full=best,
                              two_lanes_forward=forward, forward_sites=sequence["sites"])
                records[panel.name].append(record)
                sums[panel.name].update(marked_underfilled=1, gained=value-base, checked=row["measured"],
                    ambiguous=len(row["uncertain"]), gained_allowing_ambiguity=(3 if row["uncertain"] else value)-base,
                    flexible_first_full=first-base, flexible_best_full=best-base, two_lanes_forward=forward-base)
        del setup
        print("CPU relaxed support checkpoint", seed, "marked underfilled pools", len(panels), flush=True)

    report = {}
    for name, stats in sums.items():
        report[name] = dict(summary=dict(stats, ceiling=stats["oracle"]+stats["gained"],
            ceiling_allowing_ambiguity=stats["oracle"]+stats["gained_allowing_ambiguity"]), targets=records[name])
    save(ROOT / "raw/support-envelope.json", report)
    print({name: data["summary"] for name, data in report.items()})


if __name__ == "__main__":
    main()
