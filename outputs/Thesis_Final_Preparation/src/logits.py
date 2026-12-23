from pathlib import Path as P
import os,numpy as np,csv,hashlib
u=P(os.environ['U'])/'data/test'
a=[]
for seed in (9301,9302,9303):
 for arm in ('C0','C2'):
  b=np.load('raw/test/%s_%s.npz'%(seed,arm))
  src=u/('%s_%s_0000.npz'%(seed,arm));z=np.load(src)
  old={(x,int(y)):k for k,(x,y) in enumerate(zip(z['request'],z['position']))}
  pair=[(k,old[(x,int(y))]) for k,(x,y) in enumerate(zip(b['req'],b['pos'])) if (x,int(y)) in old]
  if not pair:
   a.append([seed,arm,0,0,0,'NA','NA',hashlib.sha256(src.read_bytes()).hexdigest()]);continue
  i,j=map(list,zip(*pair));x,y=b['logits'][i],z['logits'][j]
  n=np.sum(b['chosen'][i]==z['chosen'][j]);assert n==len(pair)
  np.savez_compressed('raw/P116/logits_%s_%s.npz'%(seed,arm),new_position=i,old_position=j,logits=y,chosen=z['chosen'][j])
  a.append([seed,arm,len(set(b['req'][i])),len(pair),n,np.max(abs(x-y)),(x==y).all(1).sum(),hashlib.sha256(src.read_bytes()).hexdigest()])
with open('results/logits.csv','w') as h:
 c=csv.writer(h);c.writerows([['seed','policy','requests','steps','chosen_equal','max_abs','bitwise_rows','source_sha']]+a)
print(np.sum(np.array(a,dtype=object)[:,2:5],0))
