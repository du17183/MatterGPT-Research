"""Verify replay and live endpoint denominators and generate paired summaries."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT/'raw'
FIELDS = ('target_id','condition','seed','sampling_seed','reconstruction_seed',
          'tape_sha','slices','status','native_parse','forward','tokens')
ARMS = ('baseline','typed','voltage','untyped','joint_voltage')


def read(path):
    return json.loads(path.read_bytes())


def score(pool):
    receipt = read(pool/'evaluation_runtime.json')
    assert receipt['status'] in ('DELIVERED','NO_RECONSTRUCTED_CIF'), (pool,receipt)
    assert len(list(pool.glob('draw-*.runtime.json')))==3
    for path in pool.glob('draw-*.runtime.json'):
        assert read(path)['returncode']==0
    endpoint = read(pool/'evaluation/work/endpoint_records.json')
    assert len(endpoint)==3
    if receipt['status']=='NO_RECONSTRUCTED_CIF':
        assert not any(row['geometry']['valid'] for row in endpoint)
        return dict(valid=0,unique=0,joint=0,end=None)
    result = read(pool/'pipeline_result.json')['pools'][0]
    details = read(pool/'pools.json')[0]['rows']
    assert result['unique_reasonable']==result['selected_unique']
    assert len(details)==3
    assert all(row['composition_match'] for row in details if row['valid'])
    return dict(valid=result['reasonable_cifs'],unique=result['selected_unique'],
                joint=len({row['e3'] for row in details if row['valid'] and row['joint']}),
                end=result['delivered'])


def offline():
    original=read(RAW/'edit-plan.json')
    joint=read(RAW/'joint-plan.json')
    assert len(original)==len(joint)==64
    out={}
    for arm in ARMS:
        totals=Counter()
        comparisons=[]
        rows=joint if arm=='joint_voltage' else original
        frozen=RAW/f'endpoint-{arm}'
        runtime=read(frozen/'runtime.json')
        for i, row in enumerate(rows):
            reference = row['historical']
            past=dict(valid=reference['reasonable'], unique=reference['d4_unique'], joint=reference['joint_unique'])
            if arm=='joint_voltage':
                selected=row['joint']['submitted_edits']
            elif arm=='baseline':
                selected=[]
            else:
                selected=[row['source']] if row['passed'][arm]['submitted_edit'] else []
            pool=frozen/f'pool_{i:03d}'
            if pool.is_dir():
                assert len(read(pool/'queue.json'))==3
                measured=score(pool)
                for lane in selected:
                    reqs=read(pool/'queue.json')
                    slot, = [j for j,x in enumerate(reqs) if x['proposal_draw']==lane]
                    receipt=read(pool/f'draw-{slot:03d}/receipt.json')
                    assert receipt['arm']=='b3' and receipt['input_sha256']==sha256(reqs[slot]['slices'].encode()).hexdigest()
                comparisons.append(dict(target=row['identity'],edited_lanes=selected,baseline=past,result=measured))
            else:
                assert not selected, (arm,row['identity'])
                measured=past
            totals.update({key:measured[key] for key in past})
        assert len(comparisons)==runtime['pool_count']
        out[arm]=dict(counts=dict(totals),read_replayed_pools=len(comparisons),roster_count=len(rows),
                      comparisons=comparisons)
    return out


def compact_trace(rows):
    return [[r[k] for k in FIELDS] for r in rows]


def live(phase, prefix='live'):
    seal=read(ROOT/'config/live-seal.json')
    out={}
    for name, block in seal['rosters'].items():
        if not name.startswith(phase+'-'):
            continue
        arms = {arm: RAW/f'{prefix}-{name}-{arm}' for arm in ('fixed','six','edit')}
        rosters = read(ROOT/'config'/f'roster-{name}.json')
        assert sha256((ROOT/'config'/f'roster-{name}.json').read_bytes()).hexdigest()==block['sha256']
        if not all((run/'runtime.json').is_file() for run in arms.values()):
            continue
        arm_results={}
        for arm, run in arms.items():
            samples = [score(run/f'pool_{index:03d}') for index in range(8)]
            runtime = read(run/'runtime.json')
            assert runtime['workers']==6 and runtime['pool_count']==8 and runtime['arm']=='b3'
            finish=max(s['end'] for s in samples if s['end'] is not None)
            emitted=run.with_name(run.name+'-generate')
            results=read(emitted/'results.json')
            assert 'RTX 4090' in results['device']
            arm_results[arm]=dict(**{key:sum(s[key] for s in samples) for key in ('valid','unique','joint')},
                                  seconds=finish-runtime['start'],
                                  edit_cpu_s=sum(r.get('edit_s',0) for r in results['measurements']))
        counts=Counter()
        for i, row in enumerate(rosters):
            gen=lambda arm: arms[arm].with_name(arms[arm].name+'-generate')
            b=read(arms['fixed']/f'pool_{i:03d}/queue.json')
            s=read(gen('six')/f'proposal-ledger/{i:03d}.json')['proposals']
            e=read(gen('edit')/f'edit-ledger/{i:03d}.json')
            edited=read(gen('edit')/f'proposal-ledger/{i:03d}.json')
            assert len(b)==3 and len(s)==len(e['original'])==len(edited['proposals'])==6
            assert compact_trace(b)==compact_trace(s[:3])
            assert compact_trace(s)==compact_trace(e['original'])
            assert all(r['target_id']==row['structure_group'] and r['seed']==block['checkpoint'] and
                       r['sampling_seed']==block['seed']+i for r in s)
            assert sum(x['slices']!=y['slices'] for x,y in zip(s,edited['proposals'],strict=True))==len(e['edited_lanes'])
            counts.update(edits=len(e['edited_lanes']), edited_pools=int(bool(e['edited_lanes'])),
                          submitted_edits=len(set(e['edited_lanes']) & set(edited['selected'])))
        comparison={}
        e=arm_results['edit']
        for arm, values in arm_results.items():
            values['rate']=60*values['unique']/values['seconds']
            if arm!='edit' and values['unique']:
                comparison[arm]=dict(count_pct=100*(e['unique']/values['unique']-1),
                    throughput_pct=100*(e['unique']*values['seconds']/(values['unique']*e['seconds'])-1))
        out[name]=dict(arms=arm_results,comparison=comparison,counts=dict(counts))
    return out


def main():
    phase=sys.argv[1]
    prefix=sys.argv[2] if len(sys.argv)>2 else 'live'
    out=offline() if phase=='cpu' else live(phase, prefix)
    marker = '' if prefix=='live' else f'-{prefix}'
    (RAW/f'audit-{phase}{marker}.json').write_text(json.dumps(out,indent=2)+'\n')
    for name,r in out.items():
        print(name,{key:val for key,val in r.items() if key!='comparisons'})


if __name__=='__main__':
    main()
