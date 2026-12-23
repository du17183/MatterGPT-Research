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
        baseline=read(roots['six'].with_name(roots['six'].name+'-generate')/ledger)
        old=baseline['proposals']
        paired=read(roots['fixed']/f'pool_{k:03d}/queue.json')
        entry=read(roots[arm].with_name(roots[arm].name+'-generate')/ledger)
        actual=entry['proposals']
        chosen=read(roots[arm]/f'pool_{k:03d}/queue.json')
        m=measures[arm][k]
        assert len(old)==len(actual)==m['gpu_proposals']==6 and len(entry['selected'])==len(paired)==len(chosen)==3
        assert [row['proposal_index'] for row in chosen]==entry['selected']
        assert reference.compact_trace(old[:3])==reference.compact_trace(paired)
        assert all(a[f]==b[f] for a,b in zip(old,actual,strict=True) for f in fields)
        first={}
        for epoch in m['block_epochs']:
            assert epoch['offset'] in m['block_policy']['points']
            lanes=[i for group in epoch['groups'] for i in group]
            assert len(set(lanes))==len(lanes)<=epoch['n_live']
            affected=[i for group in epoch['groups'] for i in
                      (group if m['block_policy']['design'].startswith('latin') else group[1:])]
            affected=epoch.get('changed_lanes',affected)
            for i in affected:
                first.setdefault(i,epoch['position']-1)
        for i,(a,b) in enumerate(zip(old,actual,strict=True)):
            if i not in first:
                assert m['effective_tape_sha'][i]==b['tape_sha'],(k,i)
                assert reference.compact_trace([a])==reference.compact_trace([b]),(k,i)
                continue
            w1,w2=(v['slices'].split() for v in (a,b))
            prefix=first[i]
            assert w1[:prefix]==w2[:prefix],(k,i)
            changed=int(w1!=w2)
            stats.update(activated=1,changed=changed,in_b3=changed*int(i in entry['selected']))
        for label,receipt in (('base',baseline),('new',entry)):
            for metric in ('native_valid','native_strict_graph_duplicates','topology_eligible'):
                stats[f'{label}_{metric}']+=receipt['counts'][metric]
        stats.update(pools_intervened=int(bool(first)),multi_epoch_pools=int(len(m['block_epochs'])>=2),
                     launches_base=measures['six'][k]['launches'],launches_new=m['launches'],
                     generated_tokens_base=sum(r['forward'] for r in old),
                     generated_tokens_new=sum(r['forward'] for r in actual))
    return stats


def gate(ref,new):
    a,b=Decimal(str(ref['seconds'])),Decimal(str(new['seconds']))
    ratio=100*(new['unique']/ref['unique']-1)
    rate=100*(new['rate']/ref['rate']-1)
    return dict(quantity_pct=ratio,throughput_pct=rate,quantity_pass=100*new['unique']>105*ref['unique'],
                time_pass=Decimal(new['unique'])*a>Decimal('1.05')*Decimal(ref['unique'])*b,
                quality=new['valid']>=ref['valid'] and new['joint']>=ref['joint'])


def main(phase,arm='bridge',tag='live'):
    results={}
    frozen=read(EXPS/'innovation2-q08/raw/probability.json')['checkpoints']
    for key,seal in read(ROOT/'config/live-seal.json')['rosters'].items():
        if not key.startswith(phase+'-'):
            continue
        roster=ROOT/'config'/f'roster-{key}.json'
        assert sha256(roster.read_bytes()).hexdigest()==seal['sha256']
        roots={n:RAW/f'{tag}-{key}-{n}' for n in ('six','fixed',arm)}
        if not all((r/'runtime.json').is_file() for r in roots.values()):
            continue
        arms={}
        measures={}
        for n,r in roots.items():
            arms[n],generated,measures[n]=reference.arm_scores(r)
            assert read(generated/'results.json')['weights']==frozen[str(seal['checkpoint'])],(key,n)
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
        verdict['vs_fixed']=gate(total['fixed'],total[arm])
        verdict['pass_development']=phase=='dev' and all(verdict[k] for k in ('quantity_pass','time_pass','quality'))
        verdict['pass_formal']=phase=='formal' and verdict['quality'] and all(x['strict_formal_group'] for x in results.values())
    out=dict(blocks=results,pooled=total,gate=verdict)
    suffix='' if arm=='bridge' else f'-{arm}'
    suffix+=f'-{tag}' if tag!='live' else ''
    (RAW/f'audit-{phase}{suffix}.json').write_text(json.dumps(out,indent=2)+'\n')
    for key,t in results.items():
        print(key,[(a,b['unique'],round(b['seconds'],3)) for a,b in t['arms'].items()],t['checks'])
    print(verdict)


if __name__=='__main__':
    main(*sys.argv[1:])
