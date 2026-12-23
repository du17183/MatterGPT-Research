"""Validate paired generation budgets and apply the independent staged gates."""
from collections import Counter
from decimal import Decimal
from hashlib import sha256
from importlib.util import module_from_spec,spec_from_file_location
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
EXPS=ROOT.parent
source=spec_from_file_location('reference_audit',EXPS/'innovation2-cross-wave7/src/audit.py')
reference=module_from_spec(source)
source.loader.exec_module(reference)
read=reference.read
RAW=ROOT/'raw'


def check(roots,measures,arm):
    stats=Counter()
    fields=('target_id','condition','seed','sampling_seed','reconstruction_seed','tape_sha')
    for k in range(8):
        ledger=f'proposal-ledger/{k:03d}.json'
        old=read(roots['six'].with_name(roots['six'].name+'-generate')/ledger)['proposals']
        paired=read(roots['fixed']/f'pool_{k:03d}/queue.json')
        entry=read(roots[arm].with_name(roots[arm].name+'-generate')/ledger)
        actual=entry['proposals']
        trace=measures[arm][k]['mid_edits']
        edits={x['lane']:x for x in trace}
        expected=measures[arm][k]['mid_ratio']
        assert len(edits)==len(trace)
        assert len(old)==len(actual)==6 and len(entry['selected'])==len(paired)==3
        assert reference.compact_trace(old[:3])==reference.compact_trace(paired)
        assert all(a[f]==b[f] for a,b in zip(old,actual,strict=True) for f in fields)
        for i,(a,b) in enumerate(zip(old,actual,strict=True)):
            if i not in edits:
                assert reference.compact_trace([a])==reference.compact_trace([b]),(k,i)
                continue
            e=edits[i]
            prefix=e['receiver_prefix'].split()
            donor=e['donor_prefix'].split()
            w1,w2=(q['slices'].split() for q in (a,b))
            fir=old[e['donor']]['slices'].split()
            assert e['donor']!=i and e['donor'] not in edits and i>0
            assert w1[:len(prefix)]==prefix and len(prefix)==len(donor)
            assert w2[:len(donor)]==donor==fir[:len(donor)]
            assert fir[len(donor)]==e['old_label'] and w2[len(donor)]==e['new_label'] and e['old_label']!=e['new_label']
            assert 0<e['replacement_p'] and e['replacement_p']>=expected*e['original_p']
            stats.update(transfers=1,altered_native=int(b['native_parse']),
                         in_b3=int(i in entry['selected']),duplicate_recipients=int(e['duplicate']))
        stats.update(pools_intervened=int(bool(edits)),eligible_visits=measures[arm][k]['mid_eligible_visits'])
    return stats


def gate(ref,new):
    a,b=Decimal(str(ref['seconds'])),Decimal(str(new['seconds']))
    ratio=100*(new['unique']/ref['unique']-1)
    rate=100*(new['rate']/ref['rate']-1)
    return dict(quantity_pct=ratio,throughput_pct=rate,quantity_pass=100*new['unique']>105*ref['unique'],
                time_pass=Decimal(new['unique'])*a>Decimal('1.05')*Decimal(ref['unique'])*b,
                quality=new['valid']>=ref['valid'] and new['joint']>=ref['joint'])


def main(phase,arm='joint'):
    results={}
    for key,seal in read(ROOT/'config/live-seal.json')['rosters'].items():
        if not key.startswith(phase+'-'):
            continue
        roster=ROOT/'config'/f'roster-{key}.json'
        assert sha256(roster.read_bytes()).hexdigest()==seal['sha256']
        roots={n:RAW/f'live-{key}-{n}' for n in ('six','fixed',arm)}
        if not all((r/'runtime.json').is_file() for r in roots.values()):
            continue
        arms={}
        measures={}
        for n,r in roots.items():
            arms[n],_,measures[n]=reference.arm_scores(r)
        trial,fixed=(arms[n] for n in (arm,'fixed'))
        by_10=Decimal(trial['unique'])*Decimal(str(fixed['seconds']))>Decimal('1.10')*Decimal(fixed['unique'])*Decimal(str(trial['seconds']))
        gain=100*(trial['rate']/fixed['rate']-1)
        results[key]=dict(arms=arms,checks=check(roots,measures,arm),
                          vs_fixed_pct=gain,strict_formal_group=by_10)
    total={}
    verdict={}
    if len(results)==(3 if phase=='dev' else 6):
        for n in ('six','fixed',arm):
            total[n]={key:sum(v['arms'][n][key] for v in results.values())
                      for key in ('valid','unique','joint','seconds')}
            total[n]['rate']=60*total[n]['unique']/total[n]['seconds']
        verdict=gate(total['six'],total[arm])
        verdict['pass_development']=phase=='dev' and all(verdict[k] for k in ('quantity_pass','time_pass','quality'))
        verdict['pass_formal']=phase=='formal' and verdict['quality'] and all(x['strict_formal_group'] for x in results.values())
    out=dict(blocks=results,pooled=total,gate=verdict)
    (RAW/f'audit-{phase}.json').write_text(json.dumps(out,indent=2)+'\n')
    for key,t in results.items():
        print(key,[(a,b['unique'],round(b['seconds'],3)) for a,b in t['arms'].items()],t['checks'])
    print(verdict)


if __name__=='__main__':
    main(*sys.argv[1:])
