"""Screen fragment exchange without generating extra completed candidates."""
from collections import Counter
import json
from pathlib import Path
import sys

from crossover import POINTS,certificate,shortlist

ROOT=Path(__file__).resolve().parents[1]
EXPS=ROOT.parent
sys.path.insert(0,str(EXPS/'innovation2-eos-equivalence/src'))
from upper import Grammar,Masks,Prefix,q01,read,snapshot,structure


def main():
    grammar=Grammar(read(snapshot)['stoi'])
    mask=Masks(grammar)
    truth={r['target']:r for r in read(EXPS/'innovation2-q07/raw/attribution.json')['targets']}
    totals=Counter()
    rows=[]
    for p in q01():
        target=p.target['structure_group']
        outcome=truth[target]
        words=[r['slices'].split() for r in p.rows]
        cut=next(i for i,w in enumerate(words[0]) if w.isdecimal())
        active=[]
        for step in POINTS:
            end=cut+1+step
            prefixes={i:w[:end] for i,w in enumerate(words) if len(w)>=end}
            plans=shortlist(prefixes,cut,set(),structure)
            moves=[s for s in plans if certificate(s.tokens,cut,s.start,mask,Prefix) is not None]
            if moves:
                x=moves[0]
                active.append(dict(point=step,lane=x.lane,donor=x.donor,nearest_overlap_gain=x.score[0],
                                   n_moves=len(moves)))
        totals.update(pools=1,triggered=bool(active),shortage_targets=bool(active) and outcome['ceiling']<3,
                      new_generation_slots=int(bool(active))*(3-outcome['ceiling']))
        rows.append(dict(target=target,oracle=outcome['ceiling'],actual=outcome['a3'],opportunities=active))
    (ROOT/'raw/crossover-screen.json').write_text(json.dumps(dict(totals=totals,rows=rows),indent=2)+'\n')
    print(totals)


if __name__=='__main__':
    main()
