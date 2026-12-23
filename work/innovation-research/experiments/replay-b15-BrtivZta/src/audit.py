from common15 import *
from flow14 import *
import check
torch.set_num_threads(2)
data=np.load(D/'samples.npz')
f=[r for r in rows(D/'clean.csv')];spl=['train4k','validation','unopened_mp']
for col in ['material','group','formula','z0','cif_sha']:
 assert len({r[col] for r in f if r['split'] in spl})==4512
dev=[t for b in range(3) for t in read(C/f'roster-{b}.json')]
old={ast.literal_eval(r['formula']) for r in f};panel={key(t['formula']) for t in dev}
assert len(panel)==24 and not old&panel
for t in dev:
 assert make(t['formula'])==(t['multiplicity'],t['raw'],t['phase']) and keytext(t['raw'])==key(t['formula'])
manifest=[r for s in spl[:2] for r in f if r['split']==s]
sub={int(z['row']):(i,z) for i,z in enumerate(manifest)}
headers=defaultdict(Counter)
ss=0
for j,z in enumerate(map(json.loads,(T/'data/views.jsonl').open())):
 if j not in sub:continue
 i,r=sub[j];s=txt(z['views'][0]);assert sha(s)==r['text_sha'] and z['group']==r['group'] and z['z0']==r['z0'] and z['cif_sha256']==r['cif_sha']
 a=encode(s)[1];h,aa,codes,edges=encode(s,order_atoms(a))
 assert key(Counter(aa))==ast.literal_eval(r['formula'])
 assert sha(decode(h,aa,codes))==r['canonical_sha']
 if i<4000:
  for ix in [str(sorted(Counter(aa).values())),str(len(aa)),'fallback']:headers[ix][(' '.join(h),z['system'])]+=1
 assert list(data['nodes'][i])==[ST[t] for t in aa]+[0]*(20-len(aa))
 assert list(data['codes'][i])==codes+[0]*(210-len(codes))
 assert data['energy'][i]==np.float32(z['energy']) and PHASES[data['phase'][i]]==z['system']
 ss+=1
assert ss==4256 and {k:list(v.most_common(1)[0][0]) for k,v in headers.items()}==read(C/'headers.json')
trained=[];lines=(B/'logs/train.log').read_text().splitlines()
for sd in CFG['seeds']:
 for a in CFG['arms']:
  m=read(R/f'train-{a}-{sd}.json')
  ck=M/f'{a}-{sd}.pt'
  w=torch.load(ck,weights_only=True,map_location='cpu')
  assert w['config_sha']==hashfile(C/'protocol.json') and w['arm']==a and w['seed']==sd
  torch.manual_seed(sd);model=GraphFlow(a)
  init=sha(b''.join(p.detach().numpy().tobytes() for n,p in model.named_parameters() if not n.startswith('head.')))
  assert init==m['body_sha'] and hashfile(ck)==m['sha']
  diff=sum(not torch.equal(w['model'][n],p) for n,p in model.named_parameters())
  model.load_state_dict(w['model'],strict=True)
  params=sum(t.numel() for t in w['model'].values())
  assert params==m['params'] and all(torch.isfinite(t).all() for t in w['model'].values())
  curve=np.load(R/f'curve-{a}-{sd}.npy')
  assert curve.shape==(4800,2) and np.isfinite(curve).all() and (curve[:,1]>0).all()
  recorded=[p for p in lines if p.startswith(f'{a} {sd} ')]
  for t,line in zip(m['history'],recorded,strict=True):
   k=t['step'];assert abs(curve[max(0,k-400):k,0].mean()-t['loss'])<2e-6 and abs(t['maxgrad']-curve[:k,1].max())<1e-5
   assert int(line.split()[2])==k and abs(float(line.split()[4])-t['val'])<=5.1e-7
  assert k==m['steps']==4800 and m['batch']==32 and len(recorded)==14 and m['examples']==153600
  assert any(p.startswith(f'saved {ck.name} {m["sha"]}') for p in lines)
  trained.append(dict(arm=a,seed=sd,param=params,tensors=len(w['model']),changed=diff,steps=k,batch=m['batch'],exposure=m['examples'],epochs=m['examples']/4000,graph_pairs=m['pair_states'],bits=m['bits'],train_s=m['train_s'],with_val=m['train_val_s'],flops_est=m['flops_estimate'],body=init,order=m['order_sha'],sha=m['sha']))
 for col in ('body','order','graph_pairs','bits'):
  assert len({r[col] for r in trained if r['seed']==sd})==1
dumpcsv(J/'weights.csv',trained)
y=np.array([.4,.04,.01,.03,.02,.05,.03,.42])
for grp in [[[0],[1],[2]],[[0,1,2]],[[0],[1,2]]]:
 assert json.loads(json.dumps(check.test_law(grp,y,.022)))==read(R/'cpu.json')['toy'][str(grp)]
out=dict(count=len(trained),inputs=ss,dev_overlap=len(old&panel),log_wall=float(lines[-1].split()[-1]),sum_with_val=sum(r['with_val'] for r in trained),sum_train=sum(r['train_s'] for r in trained),source_cells=[z.name for z in sorted((B/'src').glob('*.py'))])
save(J/'audit.json',out);print(out)
