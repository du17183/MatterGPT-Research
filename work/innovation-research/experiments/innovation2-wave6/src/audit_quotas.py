"""Pair global-budget effects by target inside each independent block."""
from argparse import ArgumentParser
from collections import defaultdict
import json
from pathlib import Path
from random import Random


def comparison(a,b, metric):
    a={x["target"]:x for x in a}
    b={x["target"]:x for x in b}
    assert a.keys()==b.keys()
    panels=defaultdict(list)
    for k in sorted(a):
        assert a[k]["block"]==b[k]["block"]
        panels[a[k]["block"]].append(a[k][metric]-b[k][metric])
    for k,block in panels.items():
        total_a=sum(t["candidates"] for t in a.values() if t["block"]==k)
        total_b=sum(t["candidates"] for t in b.values() if t["block"]==k)
        assert total_a==total_b==6*len(block)
    rng=Random(633253)
    rows=sum(map(len,panels.values()))
    draws=sorted(100*sum(sum(rng.choices(v,k=len(v))) for v in panels.values())/(6*rows)
                 for _ in range(18000))
    gain=100*sum(sum(x) for x in panels.values())/(6*rows)
    return dict(gain_pp=gain,ci95_pp=[draws[450],draws[-451]],
                by_block_pp={k:100*sum(v)/(6*len(v)) for k,v in panels.items()},
                deltas_by_block=dict(panels))


def main():
    p=ArgumentParser()
    p.add_argument("out",type=Path)
    p.add_argument("panels",type=Path,nargs="+")
    a=p.parse_args()
    data={}
    for f in a.panels:
        data.update(json.loads(f.read_bytes()))
    keys=("candidates","reasonable_cifs","unique_reasonable","selected_unique","joint","native")
    totals={k:{q:sum(d[q] for d in r) for q in keys} for k,r in data.items()}
    blocks={name:{str(k):{q:sum(d[q] for d in rows if d["block"]==k) for q in keys}
                    for k in sorted({d["block"] for d in rows})} for name,rows in data.items()}
    references=[("gt","uniform"),("spectrum","uniform"),("spectrum","gt"),
                ("learned-state","gt"),("learned-transformer","gt"),
                ("learned-transformer","uniform"),("learned-transformer","learned-state")]
    results={f"{x}_vs_{y}":{m:comparison(data[x],data[y],m) for m in keys[1:]}
             for x,y in references if x in data and y in data}
    a.out.write_text(json.dumps(dict(goals="stratified target contrasts under a shared block request cap",
                                    totals=totals,blocks=blocks,contrasts=results),indent=2)+"\n")

if __name__=="__main__":
    main()
