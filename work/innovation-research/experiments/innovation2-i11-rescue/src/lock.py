from metrics import *
assert not (B/'config/protocol.json').exists()
panels=[];seeds=set();comps=set()
base=['fixed','six','prior','ordinary','manual','auto']
for phase in ('dev','formal'):
 seq=base.copy();random.Random(44781+(phase=='formal')).shuffle(seq)
 trials=[(s,k) for k in range(1 if phase=='formal' else 2) for s in rosters() if s.startswith(phase+'-')]
 for i,(s,k) in enumerate(trials):
  order=seq[i:]+seq[:i]
  r=rosters()[s]; seed=r['seeds'][k]
  f=B/'config'/('roster-'+s+'.json')
  assert hashlib.sha256(f.read_bytes()).hexdigest()==r['sha256']
  if k==0:
   for a in read(f):
    c=a['composition'];assert c not in comps;comps.add(c)
  for v in range(seed,seed+8):assert v not in seeds;seeds.add(v)
  panels.append(dict(block=s,k=k,seed=seed,order=order))
assert len(comps)==64 and len(seeds)==80
for mode in ['prior','ordinary','manual','auto']:
 for s in ('geom','p0','alignn'):
  p=read(A/f'profile-{s}-{mode}.json')
  if s=='geom':
   assert [r['reasonable'] for r in p['checks']]==[True,False,True]
   assert [r['cif_sha'] for r in p['checks']]==[r['cif_sha'] for r in read(A/'profile-geom-prior.json')['checks']]
  else:assert p['checks']==91
assert len(read(A/'guard-tests.json'))==122
save(B/'config/protocol.json',dict(order=panels,arms=base,deadline_seconds=180,cores=[0,2,4,6,8,10,12,14,16],checkpoint=9301,workers=6,
    candidates={n:(3 if n=='fixed' else 6) for n in base},slots=3,
    timing='Wave1: runtime.start to max D4 delivered per 8 targets. Cold processes, no cache flush. Serial, Latin rotation, one run.',
    primary='auto vs fixed strictly >10% in EACH formal panel. Per panel valid, gap, eform, joint no loss vs fixed. Report unique separately. No substitution of manual for auto.',
    paired='all six-proposal arms identical proposal tape and final scores/outputs to six. Compare >10% vs six separately.',
    secondary='Keep speed-class pooled >=5% vs faster of fixed/six, no quality loss vs six and strictly faster than prior, on dev and formal separately. No aggregate can overrule the formal per-panel requirement.',
    ablation='Report observed paired and bootstrap effects vs ordinary, manual, prior on 6 formal groups. No model changes. No reruns, no tuning. Require correct repaired system and complete dev parity before formal.',
    mode='no Batch05, training or R3'))
print([(t['block'],t['k'],t['order']) for t in panels])
