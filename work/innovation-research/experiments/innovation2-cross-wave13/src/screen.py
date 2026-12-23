"""Screen tighter governors using only wave12 development endpoints and causal prefills."""
from collections import Counter
from decimal import Decimal
from itertools import product
import json
from pathlib import Path
from statistics import median,quantiles
import sys

ROOT=Path(__file__).resolve().parents[1]
EXPS=ROOT.parent
sys.path.insert(0,str(EXPS/'innovation2-cross-wave1/src'))
from audit import read,score

OLD=EXPS/'innovation2-cross-wave12/raw'
FIELDS=('valid','unique','joint')
ORDER=('typed_coverage','physical_coverage','typed_pair_gain','physical_pair_gain',
       'typed_js','physical_js','coverage_per_site','coverage_per_shifted',
       'coverage_to_collision','coverage_without_loop_change')
GATES=('upper_quartile','upper_half','upper_two_thirds','middle_half','sparse_positive')


def features(scored,n,changed):
    values=dict(scored)
    base=scored['typed_coverage']
    values.update(coverage_per_site=base/n,coverage_per_shifted=base/max(1,changed),
                  coverage_to_collision=base/(1+abs(scored['typed_pair_gain'])),
                  coverage_without_loop_change=base-abs(scored['loop_reduction']))
    assert all(x in values for x in ORDER)
    return values


def included(row,field,condition,limits):
    lo,mid,top,q3=limits
    val=row['features'][field]
    if not row['changed']:
        return False
    return dict(upper_quartile=val>q3,upper_half=val>mid,upper_two_thirds=val>lo,
                middle_half=lo<val<q3,sparse_positive=val>top)[condition]


def thresholds(panels,field):
    pool=[r['features'][field] for r in panels if r['changed']]
    q=quantiles(pool,n=12,method='inclusive')
    return [q[3],median(pool),q[7],q[8]]


def known(rows,picked):
    hits={r['target'] for r in picked}
    final={field:sum(r['arms']['anchored' if r['target'] in hits else 'six'][field]
                     for r in rows) for field in FIELDS}
    # Cold-start timings cannot be combined across arms by target. The summed stages below
    # provide explanatory workloads only, with no assumed overlap or throughput outcome.
    return dict(totals=final,switched=len(hits),targets=sorted(hits))


def pooled_durations(row):
    return {a:round(v['max_b3'],3) for a,v in row['arms'].items()}


def extract():
    rows=[]
    for block in 'abc':
        arms={a:OLD/f'live-dev-{block}-{a}' for a in ('six','anchored')}
        gen={a:read(p.with_name(p.name+'-generate')/'results.json')['measurements'] for a,p in arms.items()}
        for index,meta in enumerate(gen['anchored']):
            original=gen['six'][index]
            target=meta['target']
            assert target==original['target']
            docs={}
            for a,p in arms.items():
                pool=p/f'pool_{index:03d}'
                records=sorted(pool.glob('draw-*.runtime.json'))
                assert len(records)==3
                b3=[read(x) for x in records]
                measure=gen[a][index]
                ev=read(pool/'evaluation_runtime.json')
                point=score(pool)
                point.update(max_b3=max(j['end']-j['start'] for j in b3),
                             sum_b3=sum(j['end']-j['start'] for j in b3),
                             last_b3_end=max(j['end'] for j in b3),
                             gpu=measure['wall_s'],graph_steps=measure['launches']*8,
                             native=measure['native_check_finished']-measure['native_check_started'],
                             d4=ev['d4']['end']-ev['d4']['start'] if ev.get('d4') else None)
                docs[a]=point
            n=next(i for i,w in enumerate(meta['probe_prefixes'][0].split()) if w.isdecimal())-1
            changed=len(meta['site_permutation_lanes'])
            assert n>=2
            value=features(meta['first_action_scores'],n,changed)
            row=dict(target=target,block=block,features=value,changed=changed,arms=docs,
                     deltas={f:docs['anchored'][f]-docs['six'][f] for f in FIELDS})
            rows.append(row)
    return rows


def main():
    rows=extract()
    assert len(rows)==24
    baseline=known(rows,[])['totals']
    arms=read(OLD/'audit-dev.json')['pooled']
    cap_time=Decimal(arms['anchored']['unique'])*Decimal(str(arms['six']['seconds']))/(Decimal('1.05')*arms['six']['unique'])
    scores={}
    for f,gate in product(ORDER,GATES):
        hits=[]
        for block in 'abc':
            ref=[r for r in rows if r['block']!=block]
            q=thresholds(ref,f)
            hits.extend(r for r in rows if r['block']==block and included(r,f,gate,q))
        limits=thresholds(rows,f)
        fit=[r for r in rows if included(r,f,gate,limits)]
        scores[f+'|'+gate]=dict(lodo=known(rows,hits),full=known(rows,fit),limits=limits)
    verify=Counter()
    for key,policy in scores.items():
        lo=policy['lodo']['totals']
        full=policy['full']['totals']
        verify['lodo_quantity_and_guards']+=lo['unique']>=59 and lo['joint']>=40 and lo['valid']>=64
        verify['full_quantity_and_guards']+=full['unique']>=59 and full['joint']>=40 and full['valid']>=64
        verify['both_quantity_and_guards']+=(min(lo['unique'],full['unique'])>=59 and
             min(lo['joint'],full['joint'])>=40 and min(lo['valid'],full['valid'])>=64)
    end=dict(records=rows,policies=scores,baseline=baseline,qualifying=dict(verify),
             w12_full_seconds=arms['anchored']['seconds'],strict_w12_time_limit=float(cap_time))
    (ROOT/'raw/screen.json').write_text(json.dumps(end,indent=2,allow_nan=False)+'\n')
    for x in rows:
        if any(x['deltas'].values()):
            print(x['target'],x['block'],x['changed'],x['deltas'],pooled_durations(x))
    print(verify)
    for key,rec in sorted(scores.items(),key=lambda kv:(-min(kv[1][v]['totals']['unique'] for v in ('lodo','full')),
                  -min(kv[1][v]['totals']['joint'] for v in ('lodo','full')),kv[0]))[:8]:
        print(key,rec['lodo']['totals'],rec['full']['totals'])


if __name__=='__main__':
    main()
