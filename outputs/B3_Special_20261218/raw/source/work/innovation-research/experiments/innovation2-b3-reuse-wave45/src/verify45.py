"""Check W45 run coverage, source seals, successful-state accounting and cross-protocol joins."""
from pathlib import Path
from collections import Counter
import json,csv,hashlib,re
W=Path(__file__).resolve().parents[1]
read=lambda s:json.loads((W/s).read_bytes())
def check_sources(directory,items):
    for name,h in items.items():
        assert hashlib.sha256((W/directory/name).read_bytes()).hexdigest()==h,name
check_sources('.',read('config/sealed.json')['sources'])
check_sources('src',read('config/block45.json')['sources'])
cases=read('config/locked-inputs.json')
assert len(cases)==48 and not {str(x['formula']) for x in cases}&set(map(str,read('config/prior.json')))
r=list(csv.DictReader((W/'raw/summary/requests.csv').open()))
assert len({(t['id'],t['rep'],t['arm']) for t in r})==len(r)==576
print('Main',Counter((t['arm'],t['status']) for t in r))
s=read('raw/summary/stats.json')
print('Resident calls and GC',s['occupancy'])
print('Strict guard',read('raw/summary/guards.json')['budget']['all'])
print('Cold runs',read('raw/summary/isolated.json'))
assert len(read('raw/budget/checks.json'))==248
assert len(read('raw/budget/strict.json'))==744
assert read('raw/paired/completed.json')['calls']==144
assert len(list((W/'raw/isolated').glob('*/block.json')))==4
for p in (W/'reports').glob('*.md'):
    for name in re.findall(r'\]\(([^)]+)\)',p.read_text()):
        if '://' not in name:assert (p.parent/name).exists(),name
print('Coverage and source integrity OK')
strict=read('raw/summary/strict-p96.json')
assert all(strict[a]['trace']==strict[a]['cif']==strict[a]['match']==48 for a in ['A1','A3','A5'])
assert all(strict[a]['physical']==84974 for a in ['A1','A3','A5'])
assert read('raw/natural-hard/results.json')[0]['identical']
assert len(list(csv.DictReader((W/'raw/summary/strict-p96.csv').open())))==192
assert not read('raw/summary/guards.json')['differences']
assert all(v==144 for a,v in read('raw/summary/guards.json')['serial'].items() if a!='A2')
assert all(s['checks'][a]['states']==s['checks'][a]['cif']==s['checks'][a]['match']==144 for a in ['A3','A5'])
assert all(s['stability'][k]==48 for k in s['stability'])
for a in ('A3','A5'):
    assert all(int(t['grand_gc'])==(2 if a=='A3' else 0) for t in r if t['arm']==a)
print('Numerical, budget and full-service cross-checks passed')
