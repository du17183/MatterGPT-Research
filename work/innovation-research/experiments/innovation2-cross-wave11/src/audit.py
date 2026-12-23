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


def main(phase):
    complete={}
    roster=read(ROOT/'config/live-seal.json')['rosters']
    for group,rec in roster.items():
        if not group.startswith(phase+'-'):
            continue
        roster_file=ROOT/'config'/f'roster-{group}.json'
        assert sha256(roster_file.read_bytes()).hexdigest()==rec['sha256']
        roots={arm:RAW/f'live-{group}-{arm}' for arm in ('fixed','six','reserve')}
        if not all((r/'runtime.json').is_file() for r in roots.values()):
            continue
        scores={}
        measure={}
        for a,path in roots.items():
            scores[a],_,measure[a]=gate_audit.arm_scores(path)
        checks=gate_audit.audit_pair(roots,measure)
        assert checks['reserve_discarded_completed_proposals']==0
        progress=Counter()
        for m in measure['reserve']:
            chosen=set(m['site_permutation_lanes'])
            assert chosen.issubset({3,5}) and m['prefill_calls']==1
            assert m['probe_launches']==m['probe_depth']==m['discarded_probe_rows']==0
            assert not m['finished_probe_lanes']
            assert len(set(m['reserved_slots'])&chosen)<=1
            if 4 in m['anchor_slots']:
                assert 4 in m['reserved_slots']
            progress.update(alternate_admitted=len(set(m['reserved_slots'])&chosen),
                            routing_interventions=int(m['reserved_slots']!=m['default_slots']))
        complete[group]=dict(arms=scores,paired_checks=checks,reserve=progress)
    totals={}
    gate={}
    if len(complete)==(3 if phase=='dev' else 6):
        for arm in ('fixed','six','reserve'):
            totals[arm]={field:sum(v['arms'][arm][field] for v in complete.values())
                         for field in ('valid','unique','joint','seconds')}
            totals[arm]['rate']=60*totals[arm]['unique']/totals[arm]['seconds']
        base,new=totals['six'],totals['reserve']
        for group,r in complete.items():
            a,b=[r['arms'][x] for x in ('fixed','reserve')]
            r['fixed_thr_gain_pct']=100*(b['rate']/a['rate']-1)
            r['strict_fixed_threshold']=(Decimal(b['unique'])*Decimal(str(a['seconds']))>
                                         Decimal('1.10')*Decimal(a['unique'])*Decimal(str(b['seconds'])))
        q=new['unique']/base['unique']-1
        t=new['rate']/base['rate']-1
        quality=new['valid']>=base['valid'] and new['joint']>=base['joint']
        gate=dict(quantity_pct=100*q,throughput_pct=100*t,contextual_quality=quality,
                  pass_development=phase=='dev' and q>.05 and t>.05 and quality,
                  pass_formal=phase=='formal' and quality and all(r['strict_fixed_threshold'] for r in complete.values()))
    out=dict(blocks=complete,pooled=totals,gate=gate)
    (RAW/f'audit-{phase}.json').write_text(json.dumps(out,indent=2)+'\n')
    for group,r in complete.items():
        print(group,[(arm,m['unique'],round(m['seconds'],3)) for arm,m in r['arms'].items()],
              r['reserve'],r['paired_checks'])
    print(gate)


read=gate_audit.read

if __name__=='__main__':
    main(sys.argv[1])
