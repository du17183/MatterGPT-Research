from common15 import *
import warnings,logging
warnings.filterwarnings("ignore");logging.disable(logging.CRITICAL)
sys.path.insert(0,str(E/'innovation2-wave8/src'))
from grammar_snapshot import original
grammar,stamps=original(E.parent,REF);assert stamps==snap['stamps']
graphs=[];nodes=[];degs=[];checkpoints=[]
def tracer(frame,evt,arg):
 if frame.f_code.co_name=='check_SLICES':
  if evt=='return':lines.append(frame.f_lineno)
  return tracer
for a in ('A3','A3m','A2'):
 for b in range(3):
  for k in range(2):
   for i,t in enumerate(read(C/f'roster-{b}.json')):
    z=np.load(L/f'trace-{a}-{k}-{b}-{i}.npz')
    assert z['match'].all()
    x=z['graphs'];n=sum(q in EL for q in t['raw'].split());p=n*(n+1)//2
    assert x.shape==(33,6,p)
    if a!='A3':assert np.array_equal(x[0],np.load(L/f'trace-A3-{k}-{b}-{i}.npz')['graphs'][0])
    cnt=np.array([int(v).bit_count() for v in x.ravel()]).reshape(x.shape)
    inc=np.array([[int(j==u)+int(j==v) for j in range(n)] for u,v in PAIRS[:p]])
    deg=cnt@inc;occ=(cnt>0)@(inc>0).astype(int)
    pp=[np.prod(np.where(inc[None,:,:]>0,z[m][:,:,None],1.),axis=1) for m in ('p0_joint','p0_product')]
    proposals=read(R/f'live-{b}-{k}-{a}-generate/proposal-ledger/{i:03d}.json')['proposals']
    for j,r in enumerate(proposals):
     assert np.array_equal(x[-1,j],encode(r['slices'])[2])
     base=dict(arm=a,block=b,k=k,i=i,target=t['structure_group'],lane=j,tape=int(z['tape']))
     missing=np.flatnonzero(deg[-1,j]==0)
     nl=0
     if not r['native_bool']:
      lines=[];sys.settrace(tracer)
      try:result=grammar.native(r['slices'])
      finally:sys.settrace(None)
      assert not result and len(lines)==1;nl=lines[0]
     miss=[]
     for h in range(n):
      dd=deg[:,j,h];tt=np.flatnonzero(dd)
      last=int(tt[-1]) if len(tt) else -1
      if last<32:
       miss.append(h)
       nodes.append(dict(**base,node=h,atom=[w for w in t['raw'].split() if w in EL][h],initial=dd[0],last_connected=last,loss_after_step=last+1,last_degree=dd[last] if last>=0 else 0,last_pairs=occ[last,j,h] if last>=0 else 0,pre_final=dd[31],max_degree=dd.max(),joint_p0=pp[0][j,h],product_p0=pp[1][j,h],expected_edges=z['expected'][j,inc[:,h]>0].sum(),degree_history=' '.join(map(str,dd))))
      degs.append(dict(**base,node=h,degree=dd[-1],neighbors=occ[-1,j,h],pre=dd[31],init=dd[0],joint_p0=pp[0][j,h],product_p0=pp[1][j,h]))
     assert miss==missing.tolist()
     if missing.size:assert not r['raw_valid']
     graphs.append(dict(**base,n=n,missing=len(miss),initial_missing=sum(deg[0,j]==0),edges=cnt[-1,j].sum(),multi=sum(cnt[-1,j]>1),degree1=sum(deg[-1,j]==1),components=r['components'],rank=r['winding_rank'],native_stop=nl,c2=int(r['c2']),final=int(r['native_parse']),eligible=int(r['eligible'])))
    for st in range(33):
     checkpoints.append(dict(arm=a,b=b,k=k,i=i,step=st,isolated=int((deg[st]==0).sum()),uncovered=int((deg[st]==0).any(-1).sum()),loss=int(((deg[st]==0)&(deg[max(st-1,0)]>0)).sum())))
dumpcsv(J/'coverage_graphs.csv',graphs);dumpcsv(J/'lost_nodes.csv',nodes);dumpcsv(J/'degrees.csv',degs);dumpcsv(J/'coverage_steps.csv',checkpoints)
summ={}
for a in ['A3','A2','A3m']:
 g=[t for t in graphs if t['arm']==a];d=[t for t in degs if t['arm']==a];ns=[t for t in nodes if t['arm']==a]
 identity=lambda x: (x['block'],x['k'],x['i'])
 pairs=[]
 for v in g:
  if v['missing']:
   other=[t['edges'] for t in g if not t['missing'] and identity(t)==identity(v)]
   pairs.append(dict(**v,valid_sibling_edge_mean=np.mean(other) if other else None,edge_diff=v['edges']-np.mean(other) if other else None))
 dumpcsv(J/f'missing-{a}.csv',pairs)
 counter=Counter('uncovered' if r['missing'] else 'disconnected' if r['components']>1 else 'rank' if r['rank']<3 else 'other' if not r['final'] else 'OK' for r in g)
 ss=dict(ledger=counter,native_stop=Counter(r['native_stop'] for r in g),raw_disconnected=sum(t['components']>1 for t in g),raw_rank=sum(t['rank']<3 for t in g),init_graphs_missing=sum(int(t["initial_missing"]>0) for t in g),num_nodes=len(d),isolates=len(ns),loss_time=Counter(v['loss_after_step'] for v in ns),last_one_edge=sum(int(v['last_degree']==1) for v in ns),last_one_pair=sum(int(v['last_pairs']==1) for v in ns),before_final_one=sum(int(v['pre_final']==1) for v in ns),mean_degree=float(np.mean([r['degree'] for r in d])),degree1=sum(int(r['degree']==1) for r in d),expected_isolates=[float(sum(r[m] for r in d)) for m in ['joint_p0','product_p0']],edges=float(np.mean([r['edges'] for r in g])),loss_edges=float(np.mean([r['edges'] for r in pairs])),paired_diff=float(np.mean([r['edge_diff'] for r in pairs if r['edge_diff'] is not None])),less=sum(int(r['edge_diff']<0) for r in pairs if r['edge_diff'] is not None),multi=float(np.mean([r['multi'] for r in g])))
 summ[a]=ss
 print(a,ss)
save(J/'coverage.json',summ)
