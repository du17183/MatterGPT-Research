"""Replay same-sized checkpoint allocations using existing frozen C2 outcomes."""
from collections import Counter, defaultdict
from csv import DictReader
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
ARCHIVE=ROOT.parents[1]/'archive/project/experiments/P115_c2_d4_integrated_validation/data/test'


def score(rows,cap=3):
    native=[r for r in rows if r['c2_native']=='True']
    if cap is not None:
        native=native[:cap]
    valid=[r for r in native if r['c2_valid']=='True']
    structures={r['c2_geom_sha'] for r in valid if r['c2_geom_sha']}
    return dict(valid=len(valid),geom_distinct=len(structures),
                capped_geom_distinct=min(len(structures),3),
                native=len(native),joint=sum(r['c2_joint']=='True' for r in valid))


def main():
    panels=defaultdict(dict)
    with (ARCHIVE/'paired_candidate_index.csv').open(newline='') as stream:
        for row in DictReader(stream):
            panels[row['target_id']][int(row['seed']),int(row['draw'])]=row
    assert len(panels)==104 and all(len(p)==24 for p in panels.values())
    totals=defaultdict(Counter)
    groups=[]
    for target,pool in sorted(panels.items()):
        for base in (9301,9302,9303):
            alt=9301+(base-9301+1)%3
            single=[pool[base,lane] for lane in range(6)]
            dual=[pool[alt if lane%2 else base,lane] for lane in range(6)]
            arms={}
            for label,rows in (('single',single),('dual',dual)):
                arms[label]=score(rows)
                arms[label]['pool_ceiling_hash']=score(rows,None)['capped_geom_distinct']
                totals[label].update(arms[label])
            groups.append(dict(target=target,base=base,alternate=alt,arms=arms))
    (ROOT/'raw/portfolio-screen.json').write_text(json.dumps(dict(totals=totals,rows=groups),indent=2)+'\n')
    print(len(groups),totals)


if __name__=='__main__':
    main()
