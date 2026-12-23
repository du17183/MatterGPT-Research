"""Read sealed receipts only, no decisions until all pairs are complete."""
from metrics import *
d=read(A/'blocks.json')
allrows=[d[k] for k in d]
twins=sorted(set(n.split(':')[0] for n in d if n.endswith(':1')))
assert not read(A/'differences.json')
if allrows:
 vals=lambda v:[v['S'+str(i)]['seconds'] for i in range(4)]
 G=lambda a,b,c,d:[a-d,(a-b+c-d)/2,(a-c+b-d)/2]
 contrast=[G(*vals(v)) for v in allrows]
 print('G,P,C provisional means',*[round(st.mean(z),4) for z in zip(*contrast)],'matched reversals',len(twins),'S3 faster',sum(v[0]>0 for v in contrast))
 if twins:
  z=twins[-1]
  x=[G(*vals(d[z+':'+str(i)])) for i in range(2)]
  pairs=[[st.mean(v) for v in zip(*[G(*vals(d[b+':'+str(i)])) for i in range(2)])] for b in twins]
  print('paired positives',*[sum(t>0 for t in v) for v in zip(*pairs)],'means',*[round(st.mean(v),4) for v in zip(*pairs)])
