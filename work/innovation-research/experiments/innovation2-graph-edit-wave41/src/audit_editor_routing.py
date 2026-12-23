"""Measure whether valid edits survive the unchanged six-to-three router."""
from collections import Counter
import sys

from periodic import ROOT,read,save


def main():
    tag=sys.argv[1] if len(sys.argv)>1 else "live"
    counts=Counter()
    for p in sorted(ROOT.glob(f"raw/{tag}-*-a3-generate/proposal-ledger/*.json")):
        d=read(p)
        edited={i for i,q in enumerate(d["proposals"]) if q.get("edited")}
        selected=set(d["selected"])
        used=selected & edited
        counts.update(pools=1,edited_candidates=len(edited),edited_in_b3=len(used))
        if edited:
            counts.update(edited_pools=1,no_edit_used=not bool(used),
                          all_three_original=all(i<4 for i in selected))
        if used:
            counts["edited_pools_used"]+=1
    assert counts["pools"]==48
    save(ROOT/"raw/editor-routing-diagnosis.json",dict(counts))


if __name__=="__main__":
    main()
