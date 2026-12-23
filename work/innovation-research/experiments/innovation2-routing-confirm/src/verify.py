"""Audit paired cold-start experiments and every submitted proposal against frozen C2."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import json
import sys

from ondemand import distinct_eligible

EXP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(EXP.parent / "innovation2-routing-ablation/src"))
from audit import check_paired_proposals, paired_effect, read, receipts, row_id
from check_c2 import Grammar, Masks, Prefix, snapshot
from pool_selection import choose

BASE = "fixed"
TOTAL_FIELDS = ("total_s", "reasonable_unique", "reasonable_before_dedup", "d4_unique",
                "gpu_seconds", "reconstruction_cpu_s")


def check_c2(row, target, grammar, mask, counts):
    raw = target["raw"].split()
    cut = next(i for i, word in enumerate(raw) if word.isdecimal())
    forced = raw[:cut] + ["0"]
    tokens = row["slices"].split()
    assert tokens[:len(forced)] == forced, row["request_id"]
    state = Prefix(grammar)
    for pos, token in enumerate(tokens, 1):
        if pos > len(forced):
            assert grammar.stoi[token] in mask.allowed_ids(state, 416 - pos), (row["request_id"], pos)
            counts["chosen_tokens"] += 1
        state.append(token)
    if row["status"] == "EOS":
        assert grammar.stoi["<"] in mask.allowed_ids(state, 415 - len(tokens)), row["request_id"]
        counts["natural_eos"] += 1
    if row["native_parse"]:
        assert row["status"] == "EOS", row["request_id"]
    counts["proposals"] += 1


def audit(phase):
    config = read(EXP / "config" / f"{phase}.json")
    snapshot_data = read(snapshot)
    grammar = Grammar(snapshot_data["stoi"])
    mask = Masks(grammar)
    counts = {}
    blocks = {}
    arms = tuple(next(iter(config["cohorts"].values()))["order"])
    alternatives = [arm for arm in arms if arm != BASE]
    for block, spec in config["cohorts"].items():
        roster = read(EXP / "config" / f"roster-{block}.json")
        assert len(roster) == config["targets_per_block"]
        comparisons = {
            arm: receipts(EXP / "raw" / f"{phase}-{block}-{arm}", roster, spec) for arm in arms
        }
        check_paired_proposals(comparisons)
        baseline_rows = comparisons[BASE][2]
        stats = {arm: value[0] for arm, value in comparisons.items()}
        for arm, (data, _, submitted) in comparisons.items():
            assert data["clock"]["weights"] == stats[BASE]["clock"]["weights"]
            assert all(pool["end_state"] in ("DELIVERED", "NO_RECONSTRUCTED_CIF") for pool in data["pools"])
            tally = counts.setdefault(arm, Counter())
            data["supplemented_pools"] = 0
            data["same_iid_first_three_as_fixed"] = 0
            generation = EXP / "raw" / f"{phase}-{block}-{arm}-generate"
            for i, target in enumerate(roster):
                rows = submitted[i]
                is_same = [row_id(r) for r in rows[:3]] == [row_id(r) for r in baseline_rows[i]]
                data["same_iid_first_three_as_fixed"] += is_same
                if arm == "ondemand":
                    available = distinct_eligible(rows[:3])
                    assert is_same, (phase, block, i, "first three rows changed")
                    assert len(rows) == (3 if available == 3 else 6)
                    stats_file = read(generation / f"pool_{i:03d}.json")["metrics"]
                    assert stats_file["initial_eligible_graphs"] == available
                    assert len(stats_file["proposal_rounds"]) == len(rows) // 3
                    data["supplemented_pools"] += len(rows) == 6
                else:
                    assert len(rows) == (3 if arm == BASE else 6)
                if arm != BASE:
                    assert data["routed_proposals"][i] == choose(rows, 3, True, True)[1]
                for row in rows:
                    check_c2(row, target, grammar, mask, tally)
        gain = {arm: 100 * (stats[arm]["cifs_min"] / stats[BASE]["cifs_min"] - 1)
                for arm in alternatives}
        passed = {arm: value > config["threshold_pct"] for arm, value in gain.items()}
        blocks[block] = dict(stats=stats, throughput_gain_pct=gain, passes=passed)
        print(block, {arm: (round(s["total_s"], 2), s["reasonable_unique"], s["proposal"]["rows"])
                      for arm, s in stats.items()}, {k: round(v, 2) for k, v in gain.items()}, flush=True)

    totals = {}
    for arm in arms:
        results = [block["stats"][arm] for block in blocks.values()]
        totals[arm] = {key: sum(r[key] for r in results) for key in TOTAL_FIELDS}
        totals[arm]["cifs_min"] = 60 * totals[arm]["reasonable_unique"] / totals[arm]["total_s"]
        totals[arm]["proposals"] = sum(r["proposal"]["rows"] for r in results)
        totals[arm]["supplemented_pools"] = sum(r["supplemented_pools"] for r in results)
        assert counts[arm]["proposals"] == totals[arm]["proposals"]
    effects = {
        arm: dict(**paired_effect(list(blocks.values()), arm),
                  pooled_pct=100 * (totals[arm]["cifs_min"] / totals[BASE]["cifs_min"] - 1),
                  passing_blocks=sum(b["passes"][arm] for b in blocks.values()))
        for arm in alternatives
    }
    report = dict(phase=phase, blocks=blocks, totals=totals, effects=effects,
                  passes={arm: all(b["passes"][arm] for b in blocks.values()) for arm in alternatives},
                  c2=dict(frozen_source_sha=snapshot_data["stamps"], checked=counts))
    out = EXP / "raw" / f"{phase}-audit.json"
    temp = out.with_suffix(".tmp")
    temp.write_text(json.dumps(report, indent=2) + "\n")
    temp.replace(out)
    print(json.dumps(effects, indent=2))


if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("phase", choices=("confirm", "ondemand"))
    audit(parser.parse_args().phase)
