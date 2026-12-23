"""Portable release checks. Uses only stdlib and the artifacts shipped here."""
import csv,json,hashlib,math,statistics
from collections import Counter,defaultdict
from pathlib import Path
B=Path(__file__).resolve().parents[1]; D=B/'data';R=B/'raw'
def rows(p):
 with p.open() as f:return list(csv.DictReader(f))
def jl(p):
 with p.open() as f:return list(map(json.loads,f))
def sha(s):return hashlib.sha256(s.encode()).hexdigest()
a=rows(D/'attribution.csv');s=jl(R/'sources.jsonl')
assert len(a)==len(s)==771 and len({x['group'] for x in a})==771
assert Counter(z['code'] for z in a)==dict(disconnected=189,rank_low=504,index_high=6,unit_warning=70,P104_only=2)
assert sum(int(x['matched_b3']) for x in a)==5
assert sum(x['B3_impact']=='UNKNOWN' for x in a)==769
assert sum(x['alternate_CrystalNN']=='unit' and x['code'] in ['rank_low','index_high','disconnected'] for x in a)==197
assert sum(int(x['native_log_changes']) for x in a)==57
assert len(rows(D/'P102_sources.csv'))==20000
assert sum(v['flags'][2] for z in s for v in z['views'])==2198
def cert(z):
 w=z['cycle_rep'];h,k=z['hnf_cert']
 assert h==[[1,0,0],[0,1,0],[0,0,1]]
 assert all([sum(x*v[i] for x,v in zip(u,w,strict=True)) for i in range(3)]==r for r,u in zip(h,k,strict=True))
for z in s:
 for v in z['views']:
  if 'smith' in v:
   cert(v);assert v['exact_scan']==(v['lattice']==1)
for z in jl(R/'generated_certificates.jsonl'):
 cert(z);assert not z['exact_scan']
g={r['sha']:r for r in rows(D/'graphs.csv')};assert len(g)==17093
ss=json.loads((R/'sequences.json').read_text()); assert set(g)==set(ss)
ss.update(json.loads((R/'non_native.json').read_text()))
assert all(sha(v)==h for h,v in ss.items())
ledger=rows(R/'ledger.csv')
assert len(ledger)==60710
ix=rows(D/'seed_index.csv')
assert all(x['sha']==z['sha'] and int(z['ledger_row'])==i for i,(x,z) in enumerate(zip(ledger,ix,strict=True),2))
a0=[r for r in ledger if r['native']=='1'];rec=[r for r in a0 if r['receipt']=='1']
t=[r for r in rec if g[r['sha']]['kind']!='unit'];inc=[r for r in t if g[r['sha']]['kind']=='index_high']
flag=[z for z in rec if g[z['sha']]['log_lattice']=='1' or g[z['sha']]['log_cocycle']=='1']
assert (len(a0),len(rec),len(t),len(inc),len(flag))==(59579,50678,1851,169,2141)
assert all(r['valid']==r['solver']=='0' for r in flag)
assert sum(z['valid']=='1' for z in rec)==48132
assert all(r['lift']==g[r['sha']]['lift'] for r in rec)
assert all(g[r['sha']]['log_cocycle']=='1' or g[r['sha']]['log_lattice']=='1' for r in t)
for rs,s0 in [(rec,71875.421717856),(t,520.814016468),(inc,29.973454559)]:
 assert abs(math.fsum(float(r['cpu_s']) for r in rs)-s0)<1e-6
dead=rows(D/'deadlines.csv')
assert len(dead)==1187 and all(z['deadline']==z['rank']==z['connect'] for z in dead)
assert sum(z['receipt']=='1' and int(z['deadline'])>0 for z in dead)==56
meta=rows(D/'cold.csv');assert len(meta)==456
c={};same=defaultdict(list)
for r in ledger:
 k=(r['exp'],r['run'])
 if r['run'].endswith(('-rawsix','-six')):same[k].append((r['sha'],r['slot'],r['valid']))
for j in ['fixed','six','rawsix']:
 y=[z for z in meta if z['run'].endswith('-'+j) and '-dev-' in z['run']];assert len(y)==(28 if j=='rawsix' else 44)
 print(j,len(y),'unique / no-index / total cold / index service',sum(int(z['base_unique']) for z in y),sum(z['extra']=='0' for z in y),math.fsum(float(z['seconds']) for z in y),math.fsum(float(z['wall_index']) for z in y))
 for z in y:
  if j=='rawsix':
   h=(z['exp'],z['run']);assert same[h]==same[(h[0],h[1].replace('rawsix','six'))]
for lab in ('index_high','exact','native_logs'):
 q=[r for r in rows(D/'six_pool_alternatives.csv') if r['rule']==lab]
 print(lab,'drop / possible',sum(int(r['drop']) for r in q),sum(int(r['optimistic_replacements']) for r in q))
assert len(rows(D/'cpu.csv'))==63 and len(rows(D/'pool_scope.csv'))==15800
print('PASS')
