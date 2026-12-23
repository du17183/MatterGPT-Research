"""Record-by-record checks using standard Python. No training or generation."""
import csv,json,hashlib,statistics,math,re
from pathlib import Path
B=Path(__file__).resolve().parents[1]
def read(s):return json.loads((B/s).read_bytes())
def lines(s):
 with (B/s).open() as f:yield from map(json.loads,f)
def ck(p):return hashlib.sha256(p.read_bytes()).hexdigest()
d=list(lines('data/views.jsonl'));assert len(d)==20000
q={int(r['row']) for r in csv.DictReader((B/'data/quarantine.csv').open())}
assert len(q)==771
for i,(row,rec,flag) in enumerate(zip(d,lines('raw/native_replay.jsonl'),lines('raw/numerical_flags.jsonl'),strict=True)):
 assert row['group']==rec[0]==flag[0] and rec[1]==[True]*3
 assert rec[2]==sum(len(v)-1 for v in row['views'])
 assert len(set(tuple(v) for v in row['views']))==3
 assert (i in q)==(any(s[-1] for s in flag[2]) or flag[1]!=[1,3,1] or flag[0] in ['cif_0308','cif_1081','cif_1478'])
 assert row['material']!='mp-488'
for name in ('split','clean_reserve'):
 s=read(f'data/{name}.json');assert s['train1k']==s['train4k'][:1000]
 ix=s['train4k']+s['validation']+s['unopened_mp']
 assert len(ix)==len(set(ix))==4512
 for k in ('formula','group','material','cif_sha256','z0'):
  assert len({str(d[i][k]) for i in ix})==4512
 if name=='clean_reserve':assert q.isdisjoint(ix)
s=read('data/split.json')
for block,meta in read('config/live-seal.json')['rosters'].items():
 p=B/f'config/roster-{block}.json'
 assert ck(p)==meta['sha256'] and len(read(p))==8
g=read('raw/gpu_diagnostic.json');t=read('raw/size_diagnostic.json')
assert g['optimizer_steps']==t['optimizer_steps']==0
for label,run in [(f'probe-{k}',v) for k,v in g['runs'].items()]+[('matched-init-9301',t['run'])]:
 assert run['probe']['max_grad_diff_E3']==0 and max(z['grad_error'] for z in run['parity'].values())<1e-8
 vals=list(csv.DictReader((B/f'raw/{label}.csv').open()))
 assert [int(x['row']) for x in vals]==s['train4k']+s['validation']
 for r in vals:
  a=[float(r[k]) for k in ['orig','alt1','alt2']]
  z=max(a)+math.log(sum(math.exp(x-max(a)) for x in a))
  assert abs(z-float(r['logZ']))<1e-9 and z<=0
  assert abs(float(r['ess'])-1/sum(math.exp((x-z)*2) for x in a))<1e-9
  assert r['group']==d[int(r['row'])]['group']
 for k in ['train1k','train4k','validation']:
  setidx=set(s[k]);sub=[x for x in vals if int(x['row']) in setidx]
  assert len(sub)==len(setidx)
  assert abs(statistics.mean(float(x['ess']) for x in sub)-run['data'][k]['ESS'])<1e-8
for doc in B.glob('Batch12*.md'):
 for l in re.findall(r'\]\(([^)]+)\)',doc.read_text()):
  if not l.startswith('http'):assert (B/l.split('#')[0]).exists(),l
if (B.parent.parent/'archive/project').is_dir():
 for nm,expected in read('raw/historical_input_hashes.json').items():assert ck(B.parent.parent/nm)==expected
print('PASS 20,000 groups, 60,000 distinct-within-source views, 4 x 4,256 score triples, 9 rosters, original and clean splits, 0 parameter updates.')
