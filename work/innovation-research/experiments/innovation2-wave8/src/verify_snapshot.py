"""Prove that materializing the frozen tables preserves the original mask API."""
from argparse import ArgumentParser
import importlib
import json
from pathlib import Path
import sys

from grammar_snapshot import install,original


def main():
    p=ArgumentParser()
    p.add_argument("repo",type=Path)
    p.add_argument("ref",type=Path)
    p.add_argument("wave",type=Path)
    args=p.parse_args()
    g,stamps=original(args.repo,args.ref)
    sys.path.insert(0,str(args.repo/"archive/project/experiments/P30_constrained_curriculum/src"))
    native=importlib.import_module("mask30")
    sys.modules.pop("constraints")
    sys.modules.pop("mask30")
    snapshot=args.wave/"config/c2-snapshot.json"
    install(args.repo,args.ref,snapshot,lambda _:False)
    compact=importlib.import_module("mask30")
    snap=sys.modules["constraints"].Grammar(g.stoi)
    for key in ("stoi","itos","elements","labels","indices","headers","header_children","header_distance"):
        if getattr(g,key)!=getattr(snap,key):
            raise AssertionError(f"Different materialized table: {key}")
    fixed,other=native.Masks(g),compact.Masks(snap)
    checked=0
    files=sorted((args.wave/"raw").glob("378*-*-split/pool_*/queue.json"))
    pools=0
    for path in files:
        pools+=1
        for entry in json.loads(path.read_bytes()):
            a,b=native.Prefix(g),compact.Prefix(snap)
            for i,word in enumerate(entry["slices"].split()):
                a.append(word)
                b.append(word)
                for budget in (416-i,20,5):
                    if set(fixed.allowed_ids(a,budget))!=set(other.allowed_ids(b,budget)):
                        raise AssertionError((entry["request_id"],i,budget))
                    checked+=1
    if not checked:
        raise RuntimeError("Expected real GPU-generated requests")
    path=args.wave/"raw/c2-mask-equivalence.json"
    path.write_text(json.dumps(dict(frozen_artifact_sha=stamps,targets=pools,prefix_budget_checks=checked,
                                    exact=True),indent=2)+"\n")
    print(f"Verified {checked} prefix/budget pairs across {pools} actual generated pools")


if __name__=="__main__":
    main()
