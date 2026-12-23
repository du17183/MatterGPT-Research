"""Read original P290 failures and verify bounded graph-guided label edits."""
import csv
import json
import random
from pathlib import Path
from time import perf_counter

from formal173 import native_conditions
from periodic166 import parse
from lab268 import C2, TOKENS, WINDOW, dataset, state_at, new_mask, EOS

OUT = Path(__file__).resolve().parents[1]
OLD = next(OUT.parent.glob("P268_P290*")) / "P272_I04_counterexample_backtracking"

def alternate(words, pos, replacement):
    return words[:pos]+[replacement]+words[pos+1:]

def reasons(encoded):
    text = " ".join(TOKENS[k] for k in encoded)
    _, species, edges, _ = parse(text)
    return tuple(native_conditions(species,edges))

def main():
    results = []
    with (OLD/"repair_attempts.csv").open() as f:
        originals = [r for r in csv.DictReader(f) if r["method"]=="witness"]
    table = {(source,row["row_id"]):row for source in {r["source"] for r in originals}
             for row in dataset(source)[0]}
    for i, previous in enumerate(originals):
        row = table[previous["source"],previous["original"]]
        tokens = row["tokens"]
        if tokens[-1] == EOS:
            tokens = tokens[:-1]
        assert row["c2"] and not row["native"]
        positions = [k for k in range(len(tokens)-1,max(-1,len(tokens)-10),-1)
                     if state_at(tokens[:k]).phase=="image"]
        mask = new_mask()
        original_reasons = set(reasons(tokens))
        options = []
        for pos in positions:
            for tok in mask.allowed_ids(state_at(tokens[:pos]),WINDOW-pos):
                if tok == tokens[pos]:
                    continue
                edited = alternate(tokens,pos,tok)
                candidate_reasons = set(reasons(edited))
                options.append(dict(pos=pos,tok=tok,edited=edited,
                                    priority=(len(candidate_reasons),len(candidate_reasons & original_reasons),-pos,tok)))
        assert options
        priorities = {"fixed_latest": [o for o in options if o["pos"]==positions[0]],
                      "random_local": random.Random(363000+i).sample(options,len(options)),
                      "clause_order": sorted(options,key=lambda o:o["priority"])}
        for arm, ordering in priorities.items():
            started = perf_counter()
            successful = None
            count = 0
            for option in ordering[:26]:
                text = " ".join(TOKENS[k] for k in option["edited"])
                count += 1
                if C2.native(text):
                    successful = option
                    break
            record = dict(original=row["row_id"],target=row["target"],arm=arm,cap=26,calls=count,
                          elapsed_validation_s=perf_counter()-started,repair=bool(successful),
                          compared_positions=positions,enumerated=len(ordering),
                          original_clause_failures=sorted(original_reasons))
            if successful:
                target = successful["edited"]
                assert all(t in mask.allowed_ids(state_at(target[:k]),WINDOW-k) for k,t in enumerate([*target,EOS]))
                record.update(position=successful["pos"],raw=" ".join(TOKENS[k] for k in target))
            results.append(record)
    (OUT/"raw/online_repair.json").write_text(json.dumps(results,indent=2))
    print([(r["arm"],r["calls"],r["repair"]) for r in results],flush=True)

if __name__ == "__main__":
    main()
