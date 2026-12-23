"""Sensitivity only. Fix each forecast's triples and enumerate optimal or numerically tied assignments."""
from commit import *
rows=[]
for s in ['dev','confirm','test']:
 _,_,hit,_=packy(s,dict(np.load(A/(s+'_matrix.npz'))))
 scores={v['method']:int(v['total']) for v in read(R/f'{s}_scores.csv')}
 for k,M,I in actions(s):
  utility=totals(np.take_along_axis(hit,I,axis=3).sum(-1));z=totals(M)
  ok=z.max(1,keepdims=True)-z<=1.e-10
  lo=np.where(ok,utility,99).min(1);hi=np.where(ok,utility,-99).max(1)
  assert lo.sum()<=scores[k]<=hi.sum()
  rows.append(dict(panel=s,method=k,locked=scores[k],tied_blocks=int((ok.sum(1)>1).sum()),sensitive_blocks=int((lo<hi).sum()),lower=lo.sum(),upper=hi.sum()))
emit(R/'tie_sensitivity.csv',rows)
