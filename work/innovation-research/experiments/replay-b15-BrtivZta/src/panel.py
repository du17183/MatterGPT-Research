from common15 import *
from zipfile import ZipFile
cfg=read(K/'protocol.json')
train=[z for z in rows(D/'clean.csv') if z['split']=='train4k']
stats={}
for n in range(2,21):
 x=[z for z in train if int(z['nodes'])==n]
 stats[n]=dict(n=n,train=len(x),edges=np.mean([int(z['edges']) for z in x]),multi=np.mean([int(z['multi']) for z in x]))
dumpcsv(F/'proxies.csv',stats.values())
def tag(t):
 n=sum(x in EL for x in t['raw'].split());q=len(t['formula'])
 if n>=16 and stats[n]['edges']>=60:return 'large'
 if n<=9 and q==2:return 'binary_repeat'
 if n<16 and q>=3 and stats[n]['multi']>=12:return 'complex_multi'
 return 'other'
assert len(read(J/'order.json'))==2 and read(J/'audit.json')['dev_overlap']==0 and read(J/'nll_checks.json')['max_old_error']<1e-6
# No candidate or candidate performance read here except historical baselines.
old=[t for b in range(3) for t in read(C/f'roster-{b}.json')]
x={a:Counter() for a in cfg['control']}
for r in rows(B/'results/pools.csv'):
 if r['arm'] in x:x[r['arm']][r['target']]+=int(r['unique'])
cal=[];pred=Counter();rng=np.random.default_rng(cfg['rng_bootstrap'])
boot={a:np.zeros(20000) for a in x}
for group,count in cfg['strata'].items():
 targets=[r['structure_group'] for r in old if group=='representative' or tag(r)==group]
 assert len(targets)>0
 ix=rng.integers(len(targets),size=(20000,len(targets)))
 for a in x:
  scores=np.array([x[a][j] for j in targets]);est=float(scores.mean()*count)
  boot[a]+=scores[ix].mean(1)*count;pred[a]+=est
  cal.append(dict(arm=a,group=group,support=len(targets),actual=int(scores.sum()),capacity=6*len(targets),weight_n=count,extrapolate=est,source=' '.join(targets)))
dumpcsv(J/'calibration.csv',cal)
gate=max(math.ceil(z) for z in pred.values())<=274
save(J/'calibration.json',dict(projected=pred,status='OPEN' if gate else 'BLOCK',per_arm_limit=274,approx_boot_sensitivity={a:list(np.quantile(b,[.025,.975])) for a,b in boot.items()}))
print('calibration',read(J/'calibration.json'))
exc=read(F/'excluded.json');avoid={key(t) for t in exc['formula']};ids=set(exc['jid'])
assert not {key(t['formula']) for t in old}-avoid
jar=E/'innovation2-q01-oracle/data/jarvis-dft-3d-2021.zip'
assert hashfile(jar)==read(C/'roster_manifest.json')['jarvis']
with ZipFile(jar) as z,z.open('jdft_3d-8-18-2021.json') as ff:jax=json.load(ff)
for r in jax:
 if r['jid'] in ids:avoid.add(key(Counter(r['atoms']['elements'])))
rng=random.Random(cfg['shuffle']);rng.shuffle(jax)
all_rows=[];seen=set(avoid);v=set(read(D/'dataset.json')['train_types'])
for r in jax:
 c=key(Counter(r['atoms']['elements']))
 if not (2<=len(c)<=4 and sum(k for t,k in c)<=20 and c not in seen and set(dict(c))<=v):continue
 en=r['formation_energy_peratom'];gap=r['optb88vdw_bandgap']
 if not (isinstance(en,(int,float)) and -3.5<en<.25 and isinstance(gap,(int,float)) and 0<=gap<=6):continue
 m,raw,ph=make(c)
 assert keytext(raw)==c and r['jid'] not in ids
 t=dict(structure_group=r['jid'],composition=' '.join(sorted(dict(c))),property=float(en),phase=ph,gap=float(gap),raw=raw,split='jarvis-dft-3d-2021',formula=c,multiplicity=m)
 all_rows.append(t);seen.add(c)
print('eligible',len(all_rows),'by tag',Counter(tag(x) for x in all_rows),'historical',len(avoid))
selected=set()
def pick(n,fn):
 xs=[t for t in all_rows if t['structure_group'] not in selected and fn(t)][:n];assert len(xs)==n
 for t in xs:selected.add(t['structure_group'])
 return xs
panels=[]
for b in range(3):
 panel=[t for k,n in [(2,2),(3,4),(4,2)] for t in pick(n,lambda r:len(r['formula'])==k)]
 rng.shuffle(panel);panels.append(panel)
hard=[t for name,count in cfg['strata'].items() if name!='representative' for t in pick(count,lambda r:tag(r)==name)]
rng.shuffle(hard);panels+=[hard[i:i+8] for i in (0,8,16)]
assert len(selected)==48 and len(set(t['formula'] for p in panels for t in p)-avoid)==48
blocks={};panelrows=[]
for b,p in enumerate(panels):
 path=K/f'roster-{b}.json';save(path,p)
 blocks[b]=dict(sha=hashfile(path),trials=[15141200+128*b,15241200+128*b])
 for i,t in enumerate(p):
  n=sum(e in EL for e in t['raw'].split())
  panelrows.append(dict(target=t['structure_group'],formula=str(t['formula']),block=b,i=i,panel='reference' if b<3 else 'hard',group=('simple' if n<=10 else 'medium') if b<3 else tag(t),proxy=tag(t),n=n,expected_edges=stats[n]['edges'],expected_multi=stats[n]['multi'],phase=t['phase'],energy=t['property'],gap=t['gap']))
dumpcsv(F/'panel.csv',panelrows)
save(K/'roster_manifest.json',dict(jarvis=hashfile(jar),excluded=len(avoid),pool=len(all_rows),blocks=blocks,overlap=0))
# Counterbalanced process order, shifts alternate across composition blocks.
with (K/'schedule.txt').open('w') as f:
 for z in range(12):
  b=z%6;k=(b+z//6)%2;arms=cfg['arms'];o=z%5
  for a in arms[o:]+arms[:o]:print(b,k,cfg['seeds'][k],blocks[b]['trials'][k],a,file=f)
print(Counter(z['group'] for z in panelrows))
