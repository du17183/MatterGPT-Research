"""Lock the earliest viable rule and evaluate its historical full-arm replay."""
import json
from pathlib import Path
from statistics import quantiles

ROOT=Path(__file__).resolve().parents[1]
raw=json.loads((ROOT/'raw/prefill.json').read_bytes())
selected='support_fraction|lower_quartile'
assert raw['policies'][selected]['net_unique_delta']==3 and raw['policies'][selected]['b_kept']
values=[r['features']['support_fraction'] for r in raw['rows']]
threshold=quantiles(values,n=4,method='inclusive')[0]
retrospective=[r for r in raw['rows'] if r['features']['support_fraction']<threshold]
rule=dict(policy=selected,cutoff=threshold,operator='<',scope='old_wave4_development_only',
          parameter_training=False,pooled_replay=dict(pools=len(retrospective),
          net_unique_delta=sum(r['orbit']-r['baseline'] for r in retrospective),
          b_preserved=all(r['target']!='JVASP-79050' for r in retrospective),
          targets=[r['target'] for r in retrospective]))
assert rule['pooled_replay']['net_unique_delta']>=3 and rule['pooled_replay']['b_preserved']
(ROOT/'config/rule.json').write_text(json.dumps(rule,indent=2)+'\n')
print(rule)
