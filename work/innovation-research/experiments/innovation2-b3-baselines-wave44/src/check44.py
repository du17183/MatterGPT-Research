"""Validate counts, budget ownership, report references and unmodified pre-seal in plain Python."""
from pathlib import Path
import hashlib,csv,json,collections,re
W=Path(__file__).resolve().parents[1]
read=lambda p:json.loads((W/p).read_bytes())
def table(s):return list(csv.DictReader((W/'raw/summary'/s).open()))
for name,h in read('config/sealed.json')['sources'].items():
    assert hashlib.sha256((W/name).read_bytes()).hexdigest()==h
cases=read('config/locked-inputs.json')
assert len({str(r['formula']) for r in cases})==12
rr=table('requests.csv')
assert len(rr)==144 and all(r['status']=='UNIQUE_CIF' for r in rr)
assert len({(r['rep'],r['id'],r['arm']) for r in rr})==144
assert all(int(r['grand_gc'])==2*(r['arm']=='A3') for r in rr)
for a in ['A0','A1','A2','A3']:
    q=[r for r in rr if r['arm']==a]
    assert len(q)==36
    print(a,{k:round(sum(float(r[k]) for r in q),6) for k in ['wall_s','solver_s','gc_s','nonoptimizer_s','core_s','nfev','physical','nit']})
for arm,n in [('A1',36),('A2',24),('A3',36)]:
    p=[r for r in table('pairs.csv') if r['arm']==arm]
    assert len(p)==36 and sum(int(r['match']) for r in p)==36
    assert all(sum(int(r[k]) for r in p)==n for k in ('objectives','g','states','cif'))
for name in ['strict','bridge']:
    for e in ['Eorig','E0','E1']:
        br=[r for r in table('bridge.csv') if r['stack']==r['ref']==name+'-'+e]
        assert len(br)==3 and all(r['match']=='1' for r in br)
        assert all(sum(int(r[k]) for r in br)==(3 if name=='strict' else 1) for k in ('states','cif'))
assert all(r['states']==r['cif']=='1' for r in table('bridge.csv') if r['ref']!=r['stack'])
tt=read('raw/budget/concurrency.json')
for k in ['workers','b3_with_owner_lock']:
    assert len(tt[k])==12
    for r in tt[k]:
        assert sum(r['grants'])==1 and r['worker_rows']==(36 if k=='workers' else 0)
hard=[r for r in table('budget.csv') if r['protocol']=='hard']
assert len(hard)==78 and sum(int(r['denied']) for r in hard)==75
for r in hard:
    assert int(r['rows'])<=(int(r['cap'])) and int(r['rows'])==int(r['fg'])*(1+int(r['n']))
    assert r['inflight']==r['reserve_left']=='0'
f=read('raw/fg-replay/analysis.json')
assert [f['wall_s'][a]['count'] for a in ['A0','A1','A2','A3']]==[375,375,370,375]
assert len(list((W/'reports').glob('W44*.md')))==8
for p in (W/'reports').glob('*.md'):
    for link in re.findall(r'\]\(([^)]+)\)',p.read_text()):
        if '://' not in link:assert (p.parent/link).exists(),(p,link)
print('OK 144 full runs, 108 pairs, 36 bridge runs, 78 hard cases, 24 contention trials, 375 reference FG, 8 reports')
