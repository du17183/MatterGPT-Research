"""Verify matched views, frozen budgets and staged decisions."""
from collections import Counter
from decimal import Decimal
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
EXPS=ROOT.parent
source=spec_from_file_location('wave7_gate_audit',EXPS/'innovation2-cross-wave7/src/audit.py')
gate_audit=module_from_spec(source)
source.loader.exec_module(gate_audit)

RAW=ROOT/'raw'
compact_trace=gate_audit.compact_trace
MATCH_FIELDS=gate_audit.MATCH_FIELDS
trace_words=gate_audit.trace_words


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
            assert len(chosen)==len(set(chosen)) and all(2<=j<6 and j!=4 for j in chosen)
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



def main(phase,candidate='blend'):
    assert candidate in ('blend','fused')
    complete={}
    roster=read(ROOT/'config/live-seal.json')['rosters']
    for group,rec in roster.items():
        if not group.startswith(phase+'-'):
            continue
        roster_file=ROOT/'config'/f'roster-{group}.json'
        assert sha256(roster_file.read_bytes()).hexdigest()==rec['sha256']
        arms=('fixed','six','fused','blend') if phase=='dev' else ('fixed','six',candidate)
        roots={arm:RAW/f'live-{group}-{arm}' for arm in arms}
        if not all((r/'runtime.json').is_file() for r in roots.values()):
            continue
        scores={}
        measure={}
        for a,path in roots.items():
            scores[a],_,measure[a]=gate_audit.arm_scores(path)
        checks=audit_pair(roots,measure)
        assert checks[candidate+'_discarded_completed_proposals']==0
        progress=Counter()
        rule=read(ROOT/'config/rule.json')
        for m in measure[candidate]:
            chosen=set(m['site_permutation_lanes'])
            copied=set(m['kv_copied_lanes'])
            proposed=set(m['prefill_alternatives'])
            assert m['probe_launches']==m['probe_depth']==m['discarded_probe_rows']==0
            assert m['prefill_calls']==1 and not m['finished_probe_lanes']
            assert chosen|copied==proposed and not chosen&copied
            assert proposed==set(map(int,m['alternative_site_orders']))
            assert proposed.issubset(rule['lanes'])
            assert all(order[0]==0 for order in m['alternative_site_orders'].values())
            intended=bool(proposed) and (m['first_action_scores']['typed_coverage']>rule['coverage_gate']
                                         and m['prompt_logp_gain']<rule['cutoff'])
            assert bool(chosen)==intended
            if candidate=='blend':
                assert intended==m['recentered_first_action']
            progress.update(kv_copied_lanes=len(copied), triggered_pools=int(bool(chosen)))
        if phase=='dev':
            for i in range(8):
                baseline,new=[measure[a][i] for a in ('fused','blend')]
                assert baseline['site_permutation_lanes']==new['site_permutation_lanes'],(group,i)
                assert baseline['probe_prefixes']==new['probe_prefixes'],(group,i)
                if new['prompt_logp_gain'] is None:
                    assert baseline['prompt_logp_gain'] is None
                else:
                    assert abs(baseline['prompt_logp_gain']-new['prompt_logp_gain'])<1e-6
        complete[group]=dict(arms=scores,paired_checks=checks,prompt_fit=progress)
    totals={}
    gate={}
    development_ablation={}
    if len(complete)==(3 if phase=='dev' else 6):
        for arm in next(iter(complete.values()))['arms']:
            totals[arm]={field:sum(v['arms'][arm][field] for v in complete.values())
                         for field in ('valid','unique','joint','seconds')}
            totals[arm]['rate']=60*totals[arm]['unique']/totals[arm]['seconds']
        base,new=totals['six'],totals[candidate]
        for group,r in complete.items():
            a,b=[r['arms'][x] for x in ('fixed',candidate)]
            r['fixed_thr_gain_pct']=100*(b['rate']/a['rate']-1)
            r['strict_fixed_threshold']=(Decimal(b['unique'])*Decimal(str(a['seconds']))>
                                         Decimal('1.10')*Decimal(a['unique'])*Decimal(str(b['seconds'])))
        q=new['unique']/base['unique']-1
        t=new['rate']/base['rate']-1
        quality=new['valid']>=base['valid'] and new['joint']>=base['joint']
        quantity_pass=100*new['unique']>105*base['unique']
        time_pass=(Decimal(new['unique'])*Decimal(str(base['seconds']))>
                   Decimal('1.05')*Decimal(base['unique'])*Decimal(str(new['seconds'])))
        gate=dict(quantity_pct=100*q,throughput_pct=100*t,contextual_quality=quality,
                  pass_development=phase=='dev' and quantity_pass and time_pass and quality,
                  pass_formal=phase=='formal' and quality and all(r['strict_fixed_threshold'] for r in complete.values()))
        if phase=='dev':
            ab=totals['fused']
            quality_ab=ab['valid']>=base['valid'] and ab['joint']>=base['joint']
            count_ab=100*ab['unique']>105*base['unique']
            time_ab=(Decimal(ab['unique'])*Decimal(str(base['seconds']))>
                     Decimal('1.05')*Decimal(base['unique'])*Decimal(str(ab['seconds'])))
            development_ablation=dict(quantity_pct=100*(ab['unique']/base['unique']-1),
                                      throughput_pct=100*(ab['rate']/base['rate']-1),
                                      contextual_quality=quality_ab,
                                      pass_development=count_ab and time_ab and quality_ab)
    out=dict(blocks=complete,pooled=totals,gate=gate,development_ablation=development_ablation)
    suffix=f'-{candidate}' if phase=='formal' else ''
    (RAW/f'audit-{phase}{suffix}.json').write_text(json.dumps(out,indent=2)+'\n')
    for group,r in complete.items():
        print(group,[(arm,m['unique'],round(m['seconds'],3)) for arm,m in r['arms'].items()],
              r['prompt_fit'],r['paired_checks'])
    print(gate)
    if development_ablation:
        print('unchanged W15 control',development_ablation)


read=gate_audit.read

if __name__=='__main__':
    main(*sys.argv[1:])
