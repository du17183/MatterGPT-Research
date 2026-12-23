"""Independently derive main contrasts from secondary clocks. Stdlib only."""
import math,json,csv,itertools,statistics as st,collections,re
from pathlib import Path
B=Path(__file__).resolve().parents[1];A=B/'raw';R=B/'report'
def read(p):return json.loads(p.read_bytes())
def rows(s):return list(csv.DictReader((A/s).open()))
def eq(a,b):assert math.isclose(a,b,abs_tol=1e-8,rel_tol=1e-9),(a,b)
times=rows('independent.csv')
result=read(A/'effects.json')
groups=collections.defaultdict(list)
armlist=['S0','S1','S2','S3']
for r in times:groups[r['block'],r['arm']].append(float(r['last_D4'])-float(r['runtime_start']))
assert len(groups)==48 and all(len(z)==2 for z in groups.values())
identity=collections.defaultdict(list)
for key in sorted(set(k for k,n in groups)):
 a,b,c,d=[st.mean(groups[key,n]) for n in armlist]
 identity['P'].append(((a+c)-(b+d))/2);identity['C'].append(((a+b)-(c+d))/2)
 identity['G'].append(a-d);identity['I'].append((a-d)-(a-b)-(a-c))
p={}
for n,v in identity.items():
 z=result['contrasts'][n]
 eq(st.mean(v),z['mean']);eq(st.mean(v[:6]),z['n08']);eq(st.mean(v[6:]),z['n16'])
 if n=='I':continue
 target=abs(st.mean(v))
 p[n]=sum(abs(st.mean(y))>=target-1e-10 for y in itertools.product(*[(x,-x) for x in v]))/4096
 eq(p[n],z['p'])
prior=0.
for idx,f in enumerate(sorted(p,key=p.get)):
 prior=min(1,max(prior,p[f]*(3-idx)));eq(prior,result['contrasts'][f]['adjusted'])
byarm={n:sum(float(r['T']) for r in times if r['arm']==n) for n in armlist}
eq(100*(byarm['S0']/byarm['S3']-1),result['overall_gain'])
eq(byarm['S0']-byarm['S3'],result['time_saved'])
eq(result['components']['C']+result['components']['P'],result['time_saved'])
seq=read(B/'config/protocol.json')['order']
assert all(v['block']==w['block'] and v['order']==w['order'][::-1] for v,w in zip(seq[:12],seq[12:]))
for load in ['n08','n16']:
 q=[v['order'] for v in seq if v['block'].startswith(load)]
 assert len(q)==12
 for idx in range(4):assert sorted(collections.Counter(y[idx] for y in q).values())==[3]*4
 assert sorted(collections.Counter(e for y in q for e in zip(y,y[1:])).values())==[3]*12
log=(B/'logs/series.log').read_text().splitlines()
expected=[(v['block'],n) for v in seq for n in v['order']]
assert log[-1]=='released' and len(expected)==96
assert [(x['block'],x['arm']) for x in times]==expected
for suffix in ['starts','complete']:
 actual=[(r.split()[0],r.split()[-2]) for r in log if r.endswith(' '+suffix)]
 assert actual==expected,(suffix,len(actual))
assert len(list(A.glob('live-*/runtime.json')))==len(list(A.glob('live-*/results.json')))==96
assert len(rows('per_target.csv'))==1152 and len(rows('slots.csv'))==3456
assert len(rows('stage_traces.csv'))==288
assert not read(A/'differences.json')
for p in R.glob('*.md'):
 bad=[x for x in re.findall(r'\]\(([^)]+)\)',p.read_text()) if not x.startswith('https://') and not (p.parent/x.split('#')[0]).exists()]
 assert not bad,(p,bad)
print('Independent S0-S3 totals, P/C/G/I, sign flips, Holm and assignment verified. No duplicate or missing launches. Report links OK.')
