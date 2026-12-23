"""Summarize all six independently sealed confirmations under the strict throughput gate."""
from decimal import Decimal
import json
from math import floor
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
raw=ROOT/'raw'
stats=json.loads((raw/'audit-formal-livefast.json').read_bytes())
assert len(stats)==6
summary={}
for key, group in stats.items():
    base,edited=(group['arms'][a] for a in ('fixed','edit'))
    threshold=Decimal('1.10')*base['unique'] * Decimal(str(edited['seconds'])) / Decimal(str(base['seconds']))
    summary[key]=dict(comparison=group['comparison'],slots_required=floor(threshold)+1,
                      max_full_delivery_seconds=24*base['seconds']/(1.10*base['unique']),
                      passed=Decimal(edited['unique'])>threshold)
cohort={}
for arm in ('fixed','six','edit'):
    rows=[g['arms'][arm] for g in stats.values()]
    outcome={k:sum(r[k] for r in rows) for k in ('valid','unique','joint','seconds')}
    outcome['rate']=60*outcome['unique']/outcome['seconds']
    cohort[arm]=outcome
decision=dict(passing_groups=sum(v['passed'] for v in summary.values()),
              formal_pass=all(v['passed'] for v in summary.values()),cohort=cohort,groups=summary)
(raw/'formal-gate.json').write_text(json.dumps(decision,indent=2)+'\n')
print(json.dumps(decision,indent=2))
