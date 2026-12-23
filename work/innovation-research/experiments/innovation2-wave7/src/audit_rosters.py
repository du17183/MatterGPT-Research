"""Check the restored test split, reduced compositions and explicitly reused holdouts."""
from argparse import ArgumentParser
from collections import Counter
import csv
from functools import reduce
from hashlib import sha256
import json
from math import gcd
from pathlib import Path
import re

PRIMARY=("303-development","303-blind","236-live-new-a","236-live-new-b",
    "353-live-new-a","353-live-new-b","354-live-new-a","354-live-new-b",
    "356-live-new-a","356-live-new-b","358-prospective-a","358-prospective-b",
    "360-prospective-a","360-prospective-b")
REUSED=("357-live-new-a","357-live-new-b")


def composition(text):
    elements=Counter(x for x in text.split() if re.fullmatch(r"[A-Z][a-z]?",x))
    divisor=reduce(gcd,elements.values(),0)
    return tuple(sorted((x,n//divisor) for x,n in elements.items()))


def slices(path):
    with path.open() as stream:
        return [r["SLICES"] for r in csv.DictReader(stream)]


def main():
    p=ArgumentParser()
    p.add_argument("experiment",type=Path)
    p.add_argument("restored_splits",type=Path)
    args=p.parse_args()
    split=args.restored_splits
    train={composition(x) for x in slices(split/"train.csv")}
    test=set(slices(split/"test.csv"))
    rosters,claimed={},set()
    base={}
    for name in (*PRIMARY,*REUSED):
        path=args.experiment/"config"/(name+".json")
        rows=json.loads(path.read_bytes())
        comps={composition(row["raw"]) for row in rows}
        assert len(comps)==len(rows)
        assert comps.isdisjoint(train)
        assert all(x["raw"] in test for x in rows)
        if name in PRIMARY:
            assert comps.isdisjoint(claimed)
            claimed.update(comps)
        base[name]=comps
        rosters[path.name]=dict(targets=len(rows),sha256=sha256(path.read_bytes()).hexdigest())
    a,b=map(base.get,REUSED)
    assert a.isdisjoint(b)
    assert a|b==base["303-blind"]
    assert not any((a|b)&base[name] for name in PRIMARY if name!="303-blind")
    result=dict(rosters=rosters,distinct_restored_test_compositions=len(claimed),
        restored_train_composition_overlap=0,unique_prospective_composition_overlap=0,
        reused_rosters={name:"303-blind" for name in REUSED},exact_restored_test_rows=True,
        split_sha256={q:sha256((split/q).read_bytes()).hexdigest() for q in ("train.csv","test.csv")})
    (args.experiment/"raw"/"all-rosters-audit.json").write_text(json.dumps(result,indent=2)+"\n")


if __name__=="__main__":
    main()
