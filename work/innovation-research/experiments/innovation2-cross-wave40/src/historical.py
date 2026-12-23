"""Recompute W37 outcomes and inspect the actual last-delivery requests."""
import csv
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
EXPS=ROOT.parent
OLD=EXPS/'innovation2-cross-wave37'
sys.path[:0]=[str(OLD/'src'),str(EXPS/'innovation2-cross-wave31/src'),
              str(EXPS/'innovation2-routing-ablation/src'),
              str(EXPS/'innovation2-routing-diverse-select/src')]
from audit_live import reference
from attribute_w27 import request
from canonical_voltage import canonical
from pool_selection import structure

read=reference.read


def evidence(x):
    clock=read(x/'runtime.json')
    metrics,generated,measures=reference.arm_scores(x)
    tables=[]
    last=None
    for i,m in enumerate(measures):
        p=x/f'pool_{i:03d}'
        decoded=read(generated/f'proposal-ledger/{i:03d}.json')['proposals'] if (generated/'proposal-ledger').exists() else read(p/'queue.json')
        keys=[]
        for row in decoded:
            cert,comp,_=structure(row['slices'].split())
            if row['native_parse'] and comp:
                keys.append(canonical(cert))
        endpoint=reference.score(p)
        tables.append(dict(pool=i,target=m['target'],periodic_duplicates=len(keys)-len(set(keys)),
                           periodic_keys=len(set(keys)),proposal_count=len(decoded),
                           per_lane=[r['forward'] for r in decoded],
                           requests=[request(p,f) for f in sorted(p.glob('draw-*.runtime.json'))],
                           metrics=endpoint,patches=m.get('prefix_splices',[])))
        if endpoint['end'] is not None and (last is None or endpoint['end']>last['metrics']['end']):
            last=tables[-1]
    latest_b3=max(last['requests'],key=lambda x:x['end'])
    end=last['metrics']['end']
    p=x/f"pool_{last['pool']:03d}"
    quality=read(p/'evaluation_runtime.json')
    ps={name:quality[name]['last_proxy_finished']-latest_b3['end'] for name in ('p0','alignn')}
    return dict(**metrics,periodic_duplicates=sum(r['periodic_duplicates'] for r in tables),
                clock=clock['start'],loop_s=sum(m['wall_s'] for m in measures),
                critical_target=last['target'],latest_b3=latest_b3,
                stages=dict(until_enqueue=latest_b3['enqueue']-clock['start'],
                            queue_wait=latest_b3['start']-latest_b3['enqueue'],
                            b3_service=latest_b3['end']-latest_b3['start'],
                            after_b3=end-latest_b3['end'],p0_after_b3=ps['p0'],alignn_after_b3=ps['alignn'],
                            d4_wait=quality['d4']['start']-latest_b3['end']-max(ps.values()),
                            d4=quality['d4']['end']-quality['d4']['start']),
                pipeline_end_offset=clock['end']-end,tables=tables)


def wave_archive():
    inventory=[]
    for i in range(1,40):
        wave=EXPS/f'innovation2-cross-wave{i}'
        files=[]
        for f in sorted((wave/'reports').glob('*.md')):
            b=f.read_bytes()
            assert b.strip()
            title=next((line.strip('# ') for line in b.decode().splitlines() if line.startswith('# ')),f.stem)
            files.append(dict(path=str(f.relative_to(EXPS)),title=title,
                              sha256=sha256(b).hexdigest(),bytes=len(b)))
        assert files,i
        inventory.append(dict(wave=i,reports=files,
                              gpu_runs=sum(1 for _ in (wave/'raw').glob('live-*/runtime.json'))))
    return inventory


def main():
    out={}
    diff=[]
    for a in 'abc':
        out[a]={}
        for arm in ('fixed','six','splice'):
            out[a][arm]=evidence(OLD/'raw'/f'live-dev-{a}-{arm}')
        for old,new in zip(out[a]['six']['tables'],out[a]['splice']['tables'],strict=True):
            assert old['target']==new['target']
            delta=new['metrics']['unique']-old['metrics']['unique']
            if delta:
                diff.append(dict(cohort=a,target=old['target'],old=old['metrics']['unique'],
                                 new=new['metrics']['unique'],delta=delta))
    totals={}
    for arm in ('fixed','six','splice'):
        values={k:sum(block[arm][k] for block in out.values())
                for k in ('seconds','unique','valid','joint','periodic_duplicates')}
        values['rate']=60*values['unique']/values['seconds']
        totals[arm]=values
    assert totals['six']['unique']==55 and totals['splice']['unique']==57
    assert totals['six']['periodic_duplicates']==16 and totals['splice']['periodic_duplicates']==9
    (ROOT/'raw/w37-source-replay.json').write_text(json.dumps(dict(groups=out,totals=totals,changed=diff),indent=2)+'\n')
    (ROOT/'raw/w01-w39-archive-index.json').write_text(json.dumps(wave_archive(),indent=2)+'\n')
    print(totals,diff)
    for arm,v in out['b'].items():
        print(arm,v['critical_target'],v['stages'],v['latest_b3'])


if __name__=='__main__':
    main()
