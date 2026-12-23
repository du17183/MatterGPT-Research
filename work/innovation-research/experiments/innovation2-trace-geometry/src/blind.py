"""Separate cross-wave policy replay. Run with all query score/label files absent."""
from common import *
from analyze import neighbors
from score import which
cpu()
j=int(sys.argv[1]);k=91-j
assert not (A/f'W{j}_truth.json').exists()and not (R/f'W{j}_scores.csv').exists()
F,H=[read(A/f'W{v}_features.csv')for v in (j,k)]
bank=collections.defaultdict(dict)
for v in read(R/f'W{k}_scores.csv'):
 if v['family']!='accepted':bank[v['id']][v['action']]=int(v['strict'])
names=list(bank[H[0]['id']]);assert names[0]=='base'
M=np.array([[bank[v['id']][a]for a in names]for v in H])
ctrl=np.array([which(a)=='control'for a in names])
out=[dict(id=v['id'])for v in F]
for usepath,tag in enumerate(['endpoints','path']):
 N=neighbors(H,F,usepath)
 for r,p in zip(out,N):
  counts=M[p].sum(0)
  r[tag+'_all']=names[counts.argmax()];r[tag+'_simple']=names[np.where(ctrl,counts,-1).argmax()]
  r[tag+'_failure_votes']=7-counts[0];r[tag+'_recoverable_votes']=M[p].max(1).sum()-counts[0]
emit(R/f'W{j}_blind.csv',out)
