"""Evaluate 50 online policies on archived tokens, outcomes and seeded tapes.

Collision separation on a shared two-bin CDF is a controlled stress test.
Archived paths are fixed; this script never counts simulated output changes as CIF.
"""
from collections import Counter
from itertools import combinations,product
import json
from pathlib import Path

import numpy as np

from block import DESIGNS,POINTS,SIGNALS,coordinate,describe,partition

ROOT=Path(__file__).resolve().parents[1]
EXPS=ROOT.parent
Q01=EXPS/'innovation2-q01-oracle'
Q07=EXPS/'innovation2-q07'
MASSES=(.50,.70,.90,.97)


def main():
    targets={row['target']:row for row in
             json.loads((Q07/'raw/attribution.json').read_bytes())['targets']}
    values={f'{rule}/{design}':Counter() for rule,design in product(SIGNALS,DESIGNS)}
    cases=[]
    for group in 'abcdefgh':
        for pool in range(8):
            queue=json.loads((Q01/f'raw/block-{group}/pool_{pool:03d}/queue.json').read_bytes())
            target=targets[queue[0]['target_id']]
            assert len(queue)==6
            seq=[row['slices'].split() for row in queue]
            prompt=len(seq[0])-queue[0]['forward']+1+int(queue[0]['status']=='EOS')
            atoms=sum(w.isalpha() and w[0].isupper() and len(w)<=2 for w in seq[0]
                      [:next(i for i,w in enumerate(seq[0]) if w.isdecimal())])
            observed=[
                {i:describe(words[:prompt+point-1],atoms,True)
                 for i,words in enumerate(seq) if queue[i]['forward']>point}
                for point in POINTS
            ]
            pairs={(r['i'],r['j']):r for r in target['pairs']}
            seed=queue[0]['sampling_seed']
            tape=np.random.default_rng(seed).random((6,416))
            item={}
            for rule in SIGNALS:
                previous={}
                pictures=[]
                touched=set()
                for point,partial in zip(POINTS,observed,strict=True):
                    groups=partition(partial,previous,rule)
                    previous=partial
                    if groups:
                        pictures.append((prompt+point-1,groups))
                        touched.update(p for g in groups for p in combinations(g,2))
                dup=sum(pairs[k]['final_pair_match'] is True for k in touched)
                dif=sum(pairs[k]['final_pair_match'] is False for k in touched)
                missing=sum(pairs[k]['final_pair_match'] is None for k in touched)
                stats=dict(active_pools=int(bool(touched)),multi_stage=int(len(pictures)>1),
                           short_active=int(bool(touched) and target['ceiling']<3),
                           observed_repeat=dup,observed_distinct=dif,unknown=missing,
                           exact_periodic_hits=sum(pairs[k]['canonical_graph_equal'] is True for k in touched))
                item[rule]=stats
                for design in DESIGNS:
                    rec=values[f'{rule}/{design}']
                    rec.update(stats)
                    for pos,groups in pictures:
                        span=int(design[-2:])
                        for lanes in groups:
                            zipped=coordinate(tape,lanes,pos,design)
                            base=tape[lanes,pos:pos+span]
                            for i,j in combinations(range(len(lanes)),2):
                                for m in MASSES:
                                    rec[f'diff_{m}']+=int(np.count_nonzero((zipped[i]<m)!=(zipped[j]<m)))
                                    rec[f'uncoupled_diff_{m}']+=int(np.count_nonzero((base[i]<m)!=(base[j]<m)))
                                rec['paired_positions']+=span
            cases.append(dict(target=target['target'],ceiling=target['ceiling'],rules=item))
    assert len(values)==50 and len(cases)==64
    (ROOT/'raw/cpu-screen-50.json').write_text(json.dumps(dict(cases=cases,variants=values),indent=2)+'\n')
    for rule in SIGNALS:
        v=values[f'{rule}/lattice24']
        print(rule,*[v[x] for x in ('active_pools','multi_stage','short_active','observed_repeat','observed_distinct','unknown','exact_periodic_hits')])
    print('screened',len(values),'on',len(cases),'archived pools')


if __name__=='__main__':
    main()
