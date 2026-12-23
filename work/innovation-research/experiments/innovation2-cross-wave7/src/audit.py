"""Audit real cold-start pairings and apply only preregistered gates."""
from collections import Counter
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
EXPS=ROOT.parent
RAW=ROOT/'raw'
sys.path.insert(0,str(EXPS/'innovation2-cross-wave1/src'))
from audit import FIELDS, compact_trace, read, score

CANDIDATES=('pool','exact')
MATCH_FIELDS=tuple(f for f in FIELDS if f not in ('slices','status','native_parse','forward','tokens'))


def arm_scores(run):
    runtime=read(run/'runtime.json')
    assert runtime['workers']==6 and runtime['pool_count']==8 and runtime['arm']=='b3'
    generated=run.with_name(run.name+'-generate')
    origin=read(generated/'results.json')
    assert 'RTX 4090' in origin['device']
    outputs=[score(run/f'pool_{i:03d}') for i in range(8)]
    valid_ends=[p['end'] for p in outputs if p['end'] is not None]
    finish=max(valid_ends) if valid_ends else runtime['end']
    counts={key:sum(row[key] for row in outputs) for key in ('valid','unique','joint')}
    metrics=dict(seconds=finish-runtime['start'],**counts)
    metrics['rate']=60*counts['unique']/metrics['seconds']
    return metrics,generated,origin['measurements']


def trace_words(text,limit):
    words=text.split()
    cut=next(i for i,w in enumerate(words) if w.isdecimal())
    return ' '.join(words[:cut+1+limit])


def audit_pair(roots,measurements):
    counts=Counter()
    fixed,six=roots['fixed'],roots['six']
    for i in range(8):
        old=read(six.with_name(six.name+'-generate')/f'proposal-ledger/{i:03d}.json')['proposals']
        direct=read(fixed/f'pool_{i:03d}/queue.json')
        assert len(old)==6 and len(direct)==3
        assert compact_trace(old[:3])==compact_trace(direct),i
        for arm in roots.keys()-{'fixed','six'}:
            path=roots[arm].with_name(roots[arm].name+'-generate')
            ledger=read(path/f'proposal-ledger/{i:03d}.json')
            rows=ledger['proposals']
            plan=measurements[arm][i]
            chosen=plan['site_permutation_lanes']
            assert len(chosen)==len(set(chosen)) and all(3<=j<6 for j in chosen)
            assert len(rows)==6 and len(ledger['selected'])==3
            assert all(row['target_id']==old[j]['target_id'] for j,row in enumerate(rows))
            assert plan['probe_prefixes']==[trace_words(row['slices'],plan['probe_depth']) for row in old],(i,arm)
            completed=[j for j,row in enumerate(old) if row['status']=='EOS' and row['forward']<=plan['probe_launches']*8]
            if 'finished_probe_lanes' in plan:
                assert set(completed).issubset(plan['finished_probe_lanes'])
                assert not set(chosen)&set(plan['finished_probe_lanes'])
            counts[f'{arm}_discarded_completed_proposals']+=len(set(completed)&set(chosen))
            assert all(x[f]==y[f] for x,y in zip(old,rows,strict=True) for f in MATCH_FIELDS)
            assert all(compact_trace([rows[j]])==compact_trace([old[j]]) for j in range(6) if j not in chosen),(i,arm)
            counts[f'{arm}_matched_prefixes']+=6
            counts[f'{arm}_matched_unmodified']+=6-len(chosen)
            counts[f'{arm}_changed_lanes']+=len(chosen)
            counts[f'{arm}_changed_in_B3']+=len(set(chosen)&set(ledger['selected']))
            counts[f'{arm}_pools_triggered']+=bool(chosen)
            counts[f'{arm}_discarded_batch_token_slots']+=plan['probe_launches']*8*plan['discarded_probe_rows']
    return dict(counts)


def summarize(phase, candidates, tag):
    output={}
    for name in read(ROOT/'config/live-seal.json')['rosters']:
        if not name.startswith(phase+'-'):
            continue
        arms=('fixed','six',*candidates)
        roots={arm:RAW/f'{tag}-{name}-{arm}' for arm in arms}
        if not all((p/'runtime.json').is_file() for p in roots.values()):
            continue
        stats={}
        measurements={}
        for a,root in roots.items():
            stats[a],_,measurements[a]=arm_scores(root)
        comparisons={}
        for a in candidates:
            comparisons[a]={}
            for base in ('six','fixed'):
                x,y=stats[a],stats[base]
                comparisons[a][base]=dict(quantity_gain_pct=100*(x['unique']/y['unique']-1),
                                          throughput_gain_pct=100*(x['rate']/y['rate']-1))
        output[name]=dict(arms=stats,comparison=comparisons,
                          paired_checks=audit_pair(roots,measurements))
    return output


def main():
    phase=sys.argv[1]
    tag=sys.argv[2] if len(sys.argv)>2 else 'live'
    candidates=CANDIDATES if phase=='dev' else tuple(sys.argv[3:])
    assert candidates and all(c in CANDIDATES for c in candidates)
    stages=summarize(phase,candidates,tag)
    totals={}
    gate={}
    if len(stages)==(3 if phase=='dev' else 6):
        for arm in ('fixed','six',*candidates):
            totals[arm]={k:sum(v['arms'][arm][k] for v in stages.values()) for k in ('valid','unique','joint','seconds')}
            totals[arm]['rate']=60*totals[arm]['unique']/totals[arm]['seconds']
        for arm in candidates:
            base,test=totals['six'],totals[arm]
            quantity=test['unique']/base['unique']-1
            speed=test['rate']/base['rate']-1
            records={}
            for name,rec in stages.items():
                fixed,trial=(rec['arms'][k] for k in ('fixed',arm))
                records[name]=(Decimal(trial['unique'])*Decimal(str(fixed['seconds']))>
                               Decimal('1.10')*Decimal(fixed['unique'])*Decimal(str(trial['seconds'])))
            budget_pass=all(v['paired_checks'][f'{arm}_discarded_completed_proposals']==0 for v in stages.values())
            gate[arm]=dict(dev_quantity_pct=100*quantity,dev_throughput_pct=100*speed,budget_pass=budget_pass,
                           phase_appropriate_guards=test['valid']>=base['valid'] and test['joint']>=base['joint'],
                           pass_development=(phase=='dev' and budget_pass and quantity>.05 and speed>.05 and
                                             test['valid']>=base['valid'] and test['joint']>=base['joint']),
                           passing_formal_threshold=records,
                           pass_formal=(phase=='formal' and budget_pass and all(records.values()) and
                                        test['valid']>=base['valid'] and test['joint']>=base['joint']))
    result=dict(blocks=stages,pooled=totals,gate=gate)
    marker='' if tag=='live' else f'-{tag}'
    (RAW/f'audit-{phase}{marker}.json').write_text(json.dumps(result,indent=2)+'\n')
    for name,row in stages.items():
        print(name,[(a,x['unique'],round(x['seconds'],3)) for a,x in row['arms'].items()],
              row['paired_checks'])
    print(gate)


if __name__=='__main__':
    main()
