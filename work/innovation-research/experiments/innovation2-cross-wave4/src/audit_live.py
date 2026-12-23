"""Check paired ground truth and complete timing on three independent development groups."""
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent/'innovation2-cross-wave1/src'))
from audit import FIELDS, compact_trace, read, score

RAW=ROOT/'raw'
COHORTS=ROOT/'config/live-seal.json'


def main():
    results={}
    for name,block in read(COHORTS)['rosters'].items():
        pair={}
        record=ROOT/'config'/f'roster-{name}.json'
        assert sha256(record.read_bytes()).hexdigest()==block['sha256']
        for arm in ('six','orbit'):
            output=RAW/f'live-{name}-{arm}'
            if not (output/'runtime.json').is_file():
                break
            evidence=read(output/'runtime.json')
            assert evidence['workers']==6 and evidence['pool_count']==8 and evidence['arm']=='b3'
            generated=output.with_name(output.name+'-generate')
            assert 'RTX 4090' in read(generated/'results.json')['device']
            pools=[score(output/f'pool_{i:03d}') for i in range(8)]
            fps=60*sum(r['unique'] for r in pools)/(max(s['end'] for s in pools if s['end'] is not None)-evidence['start'])
            wall=max(s['end'] for s in pools if s['end'] is not None)-evidence['start']
            proposals=[read(generated/f'proposal-ledger/{i:03d}.json')['proposals'] for i in range(8)]
            assert all(len(r)==6 for r in proposals)
            pair[arm]=dict(**{k:sum(v[k] for v in pools) for k in ('valid','unique','joint')},
                           seconds=wall,rate=fps,proposals=proposals)
        if len(pair)<2:
            continue
        counts=dict(tapes=0,anchor_texts=0,perm_lanes=0,changed_proposals=0)
        invariant=tuple(k for k in FIELDS if k not in ('slices','status','native_parse','forward','tokens'))
        for j,(before,after) in enumerate(zip(pair['six']['proposals'],pair['orbit']['proposals'],strict=True)):
            assert compact_trace(before[:3])==compact_trace(after[:3])
            counts['anchor_texts']+=3
            for x,y in zip(before,after,strict=True):
                assert all(x[k]==y[k] for k in invariant)
                assert x['seed']==block['checkpoint'] and x['sampling_seed']==block['seed']+j
                counts['tapes']+=1
                counts['perm_lanes']+='site_order' in y
                counts['changed_proposals']+=x['slices']!=y['slices']
        for arm in pair.values():
            del arm['proposals']
        base,new=pair['six'],pair['orbit']
        results[name]=dict(arms=pair,paired_checks=counts,count_pct=100*(new['unique']/base['unique']-1),
                           throughput_pct=100*(new['rate']/base['rate']-1))
    arm_totals={}
    for arm in ('six','orbit'):
        value={k:sum(g['arms'][arm][k] for g in results.values()) for k in ('valid','unique','joint','seconds')}
        if value['seconds']:
            value['rate']=60*value['unique']/value['seconds']
        arm_totals[arm]=value
    (RAW/'audit-live.json').write_text(json.dumps(dict(blocks=results,totals=arm_totals),indent=2)+'\n')
    for g,r in results.items():
        print(g,r)
    print(arm_totals)


if __name__=='__main__':
    main()
