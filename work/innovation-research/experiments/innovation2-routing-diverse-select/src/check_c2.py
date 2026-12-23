"""Check the frozen C2 legality of new proposal trajectories and strata marginals."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
import sys

EXP=Path(__file__).resolve().parents[1]
W8=EXP.parent/"innovation2-wave8"
sys.path.insert(0,str(W8/"src"))
from grammar_snapshot import install

REPO=EXP.parents[1]
REF=EXP.parents[3]/"slices-inverse-generation"
snapshot=W8/"config/c2-snapshot.json"
install(REPO,REF,snapshot,lambda _:False)
sys.path.insert(0,str(REPO/"archive/project/experiments/P30_constrained_curriculum/src"))
from constraints import Grammar
from mask30 import Masks, Prefix


def read(path):
    return json.loads(path.read_bytes())


def strata_grid():
    sizes=(3,6,2,4,5,1)
    width=600
    mass=(150,180,270)
    for size in sizes:
        totals=[Counter() for _ in range(size)]
        for u in range(width):
            for i in range(size):
                shifted=(u+i*(width//size))%width
                token=0 if shifted<mass[0] else 1 if shifted<sum(mass[:2]) else 2
                totals[i][token]+=1
        assert all([v[i] for i in range(3)]==list(mass) for v in totals)
    return {"group_sizes":sizes,"finite_uniform_grid":width,"each_lane_category_counts":mass}


def main():
    p=ArgumentParser()
    p.add_argument("phase",choices=("ablation","independent"))
    p.add_argument("--require-full",action="store_true")
    p.add_argument("--arm",choices=("s1n6g1","s1n3","latency","diversity"),default="s1n6g1")
    a=p.parse_args()
    grammar=Grammar(read(snapshot)["stoi"])
    mask=Masks(grammar)
    records=Counter()
    roster={}
    for f in (EXP/"config").glob("roster-*.json"):
        roster.update((row["structure_group"],row) for row in read(f))
    order=read(EXP/"config"/f"{a.phase}.json")
    for case in order["cohorts"]:
        run=EXP/"raw"/f"{a.phase}-{case}-{a.arm}"
        if not (run/"runtime.json").exists():
            if a.require_full:
                raise FileNotFoundError(run)
            continue
        for path in run.with_name(run.name+"-generate").glob("proposal-ledger/*.json"):
            for row in read(path)["proposals"]:
                target=roster[row["target_id"]]
                raw=target["raw"].split()
                cut=next(i for i,w in enumerate(raw) if w.isdecimal())
                forced=raw[:cut]+["0"]
                out=row["slices"].split()
                assert out[:len(forced)]==forced
                state=Prefix(grammar)
                for i,t in enumerate(out,1):
                    if i>len(forced):
                        allowed=mask.allowed_ids(state,416-i)
                        assert grammar.stoi[t] in allowed, (case,row["request_id"],i,t)
                        records["chosen_tokens"]+=1
                    state.append(t)
                if row["status"]=="EOS":
                    assert grammar.stoi["<"] in mask.allowed_ids(state,415-len(out))
                    records["natural_eos"]+=1
                if row["native_parse"]:
                    assert row["status"]=="EOS"
                records["proposals"]+=1
    if a.require_full:
        assert records["proposals"]==(3 if a.arm=="s1n3" else 6)*len(order["cohorts"])*order["targets_per_block"]
    output=dict(phase=a.phase,arm=a.arm,frozen_source_sha=read(snapshot)["stamps"],verified=dict(records),
                exact_partition_marginals=strata_grid())
    (EXP/"raw"/f"{a.phase}-{a.arm}-c2-check.json").write_text(json.dumps(output,indent=2)+"\n")
    print(json.dumps(output,ensure_ascii=False))


if __name__=="__main__":
    main()
