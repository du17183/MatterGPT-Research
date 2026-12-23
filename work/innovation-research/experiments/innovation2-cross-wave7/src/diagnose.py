"""Verify the old B loss and screen 50 policies without inventing mixed-arm endpoints."""
from collections import Counter
import json
from pathlib import Path
import sys

from prefix_policy import ROOT, EXPS, PROBE, prefixed, signatures, w4_policies
sys.path.insert(0,str(EXPS/'innovation2-cross-domain/src'))
from screen import Grammar, read, snapshot
from orbit_kernel import site_block

W4=EXPS/'innovation2-cross-wave4'/'raw'


def prior_pools():
    grammar=Grammar(read(snapshot)['stoi'])
    for block in 'abc':
        regular,orbit=[W4/f'live-dev-{block}-{arm}' for arm in ('six','orbit')]
        for index in range(8):
            entries=[read(p.with_name(p.name+'-generate') / f'proposal-ledger/{index:03d}.json') for p in (regular,orbit)]
            outcomes=[read(p/f'pool_{index:03d}/pipeline_result.json')['pools'][0] for p in (regular,orbit)]
            original,changed=[e['proposals'] for e in entries]
            assert len(original)==len(changed)==6
            assert [r['slices'] for r in original[:3]]==[r['slices'] for r in changed[:3]]
            words=original[0]['slices'].split()
            cut=next(j for j,w in enumerate(words) if w.isdecimal())
            _,site=site_block(words[:cut],grammar)
            yield outcomes[0]['target'],f'{block}-{index}',original,changed,*(o['selected_unique'] for o in outcomes),site


def b_loss(pools):
    target,pool,old,new,old_n,new_n,site=next(r for r in pools if r[0]=='JVASP-79050')
    assert pool=='b-1' and (old_n,new_n)==(3,2)
    variants={}
    for arm,rows in [('six',old),('orbit',new)]:
        stage=W4/f'live-dev-b-{arm}'/'pool_001'
        admitted=read(stage/'queue.json')
        endpoints=read(stage/'pools.json')[0]
        lanes=[dict(slot=r['draw'],source=int(r['proposal_request_id'].rsplit('-',1)[1]),
                    native=r['native_parse'],phase=p['geometry_status'],reasonable=p['valid'],e3=p['e3'],
                    cif_id=p['cif_sha'],eform=p['eform'],gap=p['gap'],joint=p['joint'])
               for r,p in zip(admitted,endpoints['rows'],strict=True)]
        variants[arm]=dict(lanes=lanes,all_six_counts=dict(native=sum(x['native_parse'] for x in rows),
                           connected_rank3=sum(x['components']==1 and x['winding_rank']==3 for x in rows)),
                           distances=endpoints['distance'])
    assert [r['source'] for r in variants['six']['lanes']]==[0,1,4]
    assert [r['source'] for r in variants['orbit']['lanes']]==[0,1,3]
    assert [r['e3'] for r in variants['six']['lanes']]==[0,1,2]
    assert [r['e3'] for r in variants['orbit']['lanes']]==[0,1,0]
    for q in range(2):
        assert variants['six']['lanes'][q]['cif_id']==variants['orbit']['lanes'][q]['cif_id']
    a,b=old[1]['slices'].split(),old[4]['slices'].split()
    start=next(i for i,w in enumerate(a) if w.isdecimal())+1
    mismatch=next(i for i,(x,y) in enumerate(zip(a[start:],b[start:]),1) if x!=y)
    history={}
    for d in (8,16,24,32,48):
        traces=prefixed(old,d)
        keys=[signatures(r,site)['ordered'] for r in traces]
        history[d]=dict(classes=len(set(keys)),matching_lane_4=[j for j,k in enumerate(keys) if k==keys[4] and j!=4])
    return dict(target=target,first_free_token_divergence=mismatch,history=history,variants=variants)


def underfill(pools):
    oracle=EXPS/'innovation2-q01-oracle/raw'
    count=Counter()
    for r in read(oracle/'oracle-audit.json')['targets']:
        jid=r['target']
        group=r['block']
        count[group]+=1
        folder=oracle/f'block-{group}'/f'pool_{count[group]-1:03d}'
        rows=read(folder/'queue.json')
        assert rows[0]['target_id']==jid
        yield rows,r['selected']['A3']['d4_unique']


def main():
    pools=list(prior_pools())
    report=dict(lost_composition=b_loss(pools))
    report['policies'],report['primary_by_pool']=w4_policies(pools)
    histories=Counter()
    for rows,delivered in underfill(pools):
        first=prefixed(rows)
        cut=next(i for i,w in enumerate(first[0]) if w.isdecimal())
        signatures=[tuple(s[cut:]) for s in first]
        m=len(set(signatures))
        histories[(m,int(delivered<3))]+=1
    assert sum(histories.values())==64
    report['q01_original_early_classes_vs_underfill']={f'{m}-{label}':v for (m,label),v in histories.items()}
    (ROOT/'raw/prefix-screen.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
    print(report['lost_composition']['history'])
    for name,data in report['policies'].items():
        if name.startswith('ordered|'):
            print(name,data)
    print(report['q01_original_early_classes_vs_underfill'])


if __name__=='__main__':
    main()
