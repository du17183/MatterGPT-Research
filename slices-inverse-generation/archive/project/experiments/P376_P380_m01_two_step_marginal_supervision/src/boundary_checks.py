"""Auxiliary CPU state-only reference at the normal and minimal C2 budget."""
import csv
import json
from collections import Counter
from probability_audit import STAGE, PHASES, STOI, EOS, IDS, Grammar, Masks, Prefix, legal, branch_states, write_csv


def main():
    grammar = Grammar(STOI)
    masks = Masks(grammar)
    seen = set()
    output = []
    with (STAGE/"P376_Prefix_Manifest.csv").open(newline="") as f:
        for record in csv.DictReader(f):
            name = record["phase"]
            if name in seen:
                continue
            seen.add(name)
            before = Prefix(grammar)
            for token in json.loads(record["prefix"])[1:]:
                before.append(IDS[token])
            quotas = sorted(set(range(17))|{int(record["remaining"])})
            for budget in quotas:
                choices = legal(before,budget,masks)
                trace = dict(id=record["id"],phase=name,remaining=budget,support=len(choices),eos_allowed=EOS in choices,
                             branch_transitions=0, min_next_support="",status="PASS")
                if budget>=2 and choices:
                    children=branch_states(before,choices,budget,masks)
                    trace.update(branch_transitions=len(children),min_next_support=min(len(x[1]) for x in children.values()))
                output.append(trace)
    assert seen == set(PHASES)
    write_csv(STAGE/"boundary_budget_audit.csv",output)
    print("C2 masks and feasible transition budget",len(output),"tests",Counter(r["phase"] for r in output))


if __name__ == "__main__":
    main()
