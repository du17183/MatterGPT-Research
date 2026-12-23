"""Screen 50 admission rules without inferring D4 for unmatched reconstruction tuples."""
from collections import Counter
import json
from pathlib import Path

from reserve import EXPS,POLICIES,observations,select

ROOT=Path(__file__).resolve().parents[1]


def read(path):
    return json.loads(path.read_bytes())


def trace(rows,selected):
    return tuple((rows[i]['slices'],rows[i]['reconstruction_seed'],rows[i]['native_parse']) for i in selected)


def history(wave,arms,tag):
    raw=EXPS/f'innovation2-cross-wave{wave}'/'raw'
    for block in 'abc':
        for index in range(8):
            runs={}
            for arm in arms:
                path=raw/f'{tag}-dev-{block}-{arm}'
                ledger=read(path.with_name(path.name+'-generate')/f'proposal-ledger/{index:03d}.json')
                observed=read(path/f'pool_{index:03d}'/'pipeline_result.json')['pools'][0]
                runs[arm]=ledger,observed['selected_unique']
            yield block,index,runs


def main():
    scores={f'{s}|{r:.2f}':Counter() for s,r in POLICIES}
    details=[]
    for block,index,runs in history(4,('six','orbit'),'live'):
        base,n0=runs['six']
        alternate,n1=runs['orbit']
        known={trace(base['proposals'],base['selected']):n0,trace(alternate['proposals'],alternate['selected']):n1}
        mixed=[base['proposals'][4] if j==4 else v for j,v in enumerate(alternate['proposals'])]
        target=mixed[0]['target_id']
        state=observations(mixed)
        changes={}
        for view,margin in POLICIES:
            key=f'{view}|{margin:.2f}'
            triplet=select(state,view,margin)
            chosen=trace(mixed,triplet)
            result=known.get(chosen)
            changes[key]=dict(chosen=triplet,outcome=result if result is not None else 'UNKNOWN')
            scores[key].update(total=1,evaluable=int(result is not None),
                               activated=int(triplet!=state[0]),
                               known_gain=0 if result is None else result-n0,
                               optimistic_net=(3 if result is None else result)-n0,
                               pessimistic_net=(0 if result is None else result)-n0,
                               budget=3,baseline=n0)
            if target=='JVASP-79050':
                scores[key]['b_actual']=result if result is not None else 'UNKNOWN'
                scores[key]['b_original_fifth_kept']=4 in triplet
        details.append(dict(target=target,block=block,index=index,baseline=n0,old_orbit=n1,
                            unguarded_mixed_triplet=state[0],policies=changes))
    assert len(scores)==50 and len(details)==24
    for key,rec in sorted(scores.items(),key=lambda kv:(-kv[1]['optimistic_net'],-kv[1]['known_gain']))[:12]:
        print(key,dict(rec))
    (ROOT/'raw/screen.json').write_text(json.dumps(dict(policies=scores,rows=details),indent=2)+'\n')


if __name__=='__main__':
    main()
