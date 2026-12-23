from paths14 import *
cfg=read(C/'protocol.json')
manifest=read(C/'roster_manifest.json')
order=['A3','A0','A1','A2','A3m','A1g']
assert set(cfg['live'])==set(order)
with (C/'schedule.txt').open('w') as f:
 for j,(block,k) in enumerate([(0,0),(1,1),(2,0),(0,1),(1,0),(2,1)]):
  spec=manifest['blocks'][str(block)]
  assert sha((C/f'roster-{block}.json').read_bytes())==spec['sha']
  for arm in order[j:]+order[:j]:
   print(block,k,cfg['seeds'][k],spec['trials'][k],arm,file=f)
for seed in cfg['seeds']:
 stats=[read(R/f'train-{a}-{seed}.json') for a in cfg['arms']]
 assert len({z['body_sha'] for z in stats})==len({z['order_sha'] for z in stats})==1
 assert all(z['steps']==cfg['updates'] and z['batch']==cfg['batch'] for z in stats)
 assert all(z['sha']==sha((M/f"{z['arm']}-{seed}.pt").read_bytes()) for z in stats)
 print(seed,'training fair',sum(z['train_val_s'] for z in stats))
