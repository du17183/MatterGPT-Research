"""Measure time-coupled schedules on Q01/Q07 and a controlled tail model."""
from collections import Counter
from itertools import combinations,product
import json
from pathlib import Path
import sys

import numpy as np

from temporal import COORDINATIONS,PATTERNS,coordinated

ROOT=Path(__file__).resolve().parents[1]
EXPS=ROOT.parent
sys.path.insert(0,str(EXPS/'innovation2-cross-wave31/src'))
from block import POINTS,describe,partition

TAILS=(.80,.90,.97)


def read(path):
    return json.loads(path.read_bytes())


def main():
    targets={r['target']:r for r in read(EXPS/'innovation2-q07/raw/attribution.json')['targets']}
    trials=list(product(PATTERNS,COORDINATIONS))
    totals={f'{p}/{s}':Counter() for p,s in trials}
    records=[]
    for group in 'abcdefgh':
        for i in range(8):
            q=read(EXPS/f'innovation2-q01-oracle/raw/block-{group}/pool_{i:03d}/queue.json')
            target=targets[q[0]['target_id']]
            seq=[r['slices'].split() for r in q]
            prompt=len(seq[0])-q[0]['forward']+1+int(q[0]['status']=='EOS')
            n=sum(w.isalpha() and w[0].isupper() and len(w)<=2
                  for w in seq[0][:next(j for j,w in enumerate(seq[0]) if w.isdecimal())])
            old={}
            seed=q[0]['sampling_seed']
            tape=np.random.default_rng(seed).random((6,416))
            pair={(r['i'],r['j']):r for r in target['pairs']}
            result=[]
            for point in POINTS:
                now={lane:describe(words[:prompt+point-1],n)
                     for lane,words in enumerate(seq) if q[lane]['forward']>point}
                groups=partition(now,old,'quotient_high')
                old=now
                for lanes in groups:
                    start=prompt+point-1
                    iid=tape[lanes,start:start+24].reshape(len(lanes),8,3)
                    for p,s in trials:
                        coord=coordinated(tape,lanes,start,seed,p,s).reshape(len(lanes),8,3)
                        assert np.array_equal(np.sort(iid,axis=1),np.sort(coord,axis=1))
                        rec=totals[f'{p}/{s}']
                        rec['cohorts']+=1
                        for threshold in TAILS:
                            u,v=(z>threshold for z in (iid,coord))
                            for label,mask in (('base',u),('new',v)):
                                joint=mask.sum(-1)>=2
                                rec[f'{label}_joint_edge_{threshold}']+=int(joint.sum())
                                rec[f'{label}_opportunity_lanes_{threshold}']+=int(joint.any(1).sum())
                                rec[f'{label}_any_tail_edge_{threshold}']+=int(mask.any(2).sum())
                                for a,b in combinations(range(len(lanes)),2):
                                    if pair[(lanes[a],lanes[b])]['final_pair_match'] is True:
                                        rec[f'{label}_repeat_asymmetry_{threshold}']+=int(
                                            np.count_nonzero(joint[a]!=joint[b]))
                    result.append(dict(point=point,lanes=lanes))
            records.append(dict(target=target['target'],ceiling=target['ceiling'],cohorts=result))
    assert len(records)==64 and len(totals)==50
    (ROOT/'raw/cpu-screen-50.json').write_text(json.dumps(dict(rows=records,variants=totals),indent=2)+'\n')
    for policy in ('coherent/stagger','endpoints/independent','lace/mirror'):
        print(policy,totals[policy])
    print('screened',len(totals),'on',len(records),'archived pools')


if __name__=='__main__':
    main()
