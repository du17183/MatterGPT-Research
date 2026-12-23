"""Screen 50 blockwise categorical orders with real prefix histories.

The categorical stress distribution is an explicit shared proxy. It tests whether
the order can separate actions; it does not predict a CIF or replay new logits.
"""
from collections import Counter
from itertools import combinations,product
import json
from pathlib import Path
import sys

import numpy as np

from semantic import FEATURES,STRENGTHS,action_order,signals

ROOT=Path(__file__).resolve().parents[1]
EXPS=ROOT.parent
sys.path.insert(0,str(EXPS/'innovation2-cross-wave31/src'))
from block import POINTS,coordinate,describe,partition


def read(path):
    return json.loads(path.read_bytes())


def main():
    vocabulary=read(EXPS/'innovation2-wave8/config/c2-snapshot.json')['stoi']
    vocab=[v for v,i in sorted(vocabulary.items(),key=lambda x:x[1])]
    targets={r['target']:r for r in read(EXPS/'innovation2-q07/raw/attribution.json')['targets']}
    trials=list(product(FEATURES,STRENGTHS))
    totals={f'{f}/{s}':Counter() for f,s in trials}
    records=[]
    for group in 'abcdefgh':
        for i in range(8):
            q=read(EXPS/f'innovation2-q01-oracle/raw/block-{group}/pool_{i:03d}/queue.json')
            target=targets[q[0]['target_id']]
            seq=[r['slices'].split() for r in q]
            prompt=len(seq[0])-q[0]['forward']+1+int(q[0]['status']=='EOS')
            n=sum(w.isalpha() and w[0].isupper() and len(w)<=2
                  for w in seq[0][:next(j for j,w in enumerate(seq[0]) if w.isdecimal())])
            node_ids=[vocabulary[str(j)] for j in range(n)]
            im_ids=[i for i,v in enumerate(vocab) if len(v)==3 and set(v)<=set('o+-')]
            old={}
            tape=np.random.default_rng(q[0]['sampling_seed']).random((6,416))
            pair={(r['i'],r['j']):r for r in target['pairs']}
            result=[]
            for point in POINTS:
                now={lane:describe(words[:prompt+point-1],n)
                     for lane,words in enumerate(seq) if q[lane]['forward']>point}
                groups=partition(now,old,'quotient_high')
                if not groups:
                    old=now
                    continue
                infos={f:{k:signals(v,old.get(k,v),n,f) for k,v in now.items()} for f in FEATURES}
                old=now
                for lanes in groups:
                    start=prompt+point-1
                    u=coordinate(tape,lanes,start,'lattice24')
                    phase=(point+1+np.arange(24))%3
                    catalog=np.broadcast_to(np.arange(len(vocab)),(len(lanes),len(vocab))).copy()
                    for f,s in trials:
                        for idx,lane in enumerate(lanes[1:],1):
                            catalog[idx]=action_order(vocab,n,infos[f][lane],
                                [infos[f][other] for other in lanes if other!=lane],s)
                        report=totals[f'{f}/{s}']
                        report['cohorts']+=1
                        for allowed,image_only in ((node_ids,False),(im_ids,True)):
                            # The frozen model is not replayed. Use concentrated common
                            # actions to stress semantic interval ordering on each phase.
                            scores=np.power(.55,np.arange(len(allowed)))
                            prob=dict(zip(sorted(allowed),scores/scores.sum(),strict=True))
                            sampled=[]
                            unchanged=[]
                            use=(phase==2)==image_only
                            iso=np.array(sorted(allowed))
                            cumulative=np.cumsum([prob[k] for k in iso])
                            for j,order in enumerate(catalog):
                                ids=[k for k in order if k in prob]
                                sums=np.cumsum([prob[k] for k in ids])
                                sampled.append(np.array(ids)[np.searchsorted(sums,u[j,use],side='right')])
                                unchanged.append(iso[np.searchsorted(cumulative,u[j,use],side='right')])
                            for a,b in combinations(range(len(lanes)),2):
                                d=pair[(lanes[a],lanes[b])]['final_pair_match']
                                key='same' if d is True else 'distinct' if d is False else 'unknown'
                                report[key+'_positions']+=int(use.sum())
                                report[key+'_diverge']+=int(np.count_nonzero(sampled[a]!=sampled[b]))
                                report[key+'_block_only']+=int(np.count_nonzero(unchanged[a]!=unchanged[b]))
                    result.append(dict(point=point,lanes=lanes))
            records.append(dict(target=target['target'],ceiling=target['ceiling'],cohorts=result))
    assert len(records)==64 and len(totals)==50
    (ROOT/'raw/cpu-screen-50.json').write_text(json.dumps(dict(rows=records,variants=totals),indent=2)+'\n')
    for p in ('cycle/paired','incidence/self','voltage/peer2'):
        print(p,totals[p])
    print('screened',len(totals),'on',len(records),'archived pools')


if __name__=='__main__':
    main()
