from pathlib import Path
import subprocess
# Build a separate audit binary. Primary kernel and its receipts stay intact.
src=Path('src/enum.cpp').read_text()
src=src.replace('Dist,BS};','Dist,BS,OnlyK,OnlyU};').replace('close=A>=Stop && A<=Lazy','close=(A>=Stop && A<=Lazy)||A==OnlyU||A==OnlyK').replace('eager=A==Index || A==Join','eager=A==Index || A==Join||A==OnlyK||A==OnlyU')
src=src.replace('paid+=min(K-paid,count);','if constexpr(A!=OnlyU) paid+=min(K-paid,count); if constexpr(A==OnlyK){if(used>=U)return paid>=K;}').replace('return paid>=K||used>=U;', 'if constexpr(A==OnlyU)return used>=U; if constexpr(A==OnlyK)return paid>=K; return paid>=K||used>=U;')
src=src.replace('R(BS);default:', 'R(BS);R(OnlyK);R(OnlyU);default:')
s=Path('src/diag.cpp').read_text().replace('#include "enum.cpp"',src)
s=s.replace('if(arm==0)challenge<StaticTail>', 'if(arm==4 || arm==8 || arm==9)unrelated(arm,nb,n,K,U,buf,rep,d); if(arm==0)challenge<StaticTail>')
Path('build/quota.cpp').write_text(s)
for opt in ['O2','O3']:
 subprocess.run(['g++','-std=c++17','-'+opt,'-mpopcnt','-Wl,-Bsymbolic','-fPIC','-shared','build/quota.cpp','-o','build/'+opt+'.so'],check=True)
from common import *
import random
variants={opt:load(opt) for opt in ['O2','O3']}
names={4:'Join',0:'Reverse',8:'NoUStop',9:'NoKStop'}
rng=random.Random(7932);order=list(names);opts=list(variants)
rows=[r for r in panels() if r['family']=='GFN'];rng.shuffle(rows)
q=(500,20)
with open('raw/quota.csv','w') as f:
 for row in rows:
  t=matrix(row);gold=reference(t,[q])[q];y=np.empty_like(gold)
  batches={}
  for o in opts:
   for j in order:
    y.fill(-1);d=execute(t,q,j,y,1,variants[o]);assert np.array_equal(y,gold)
    batches[o,j]=max(1,min(240,round(710000/d[0])))
  for rep in range(9):
   rng.shuffle(opts)
   for o in opts:
    rng.shuffle(order)
    for rank,j in enumerate(order):
     y.fill(-1);b=batches[o,j];d=execute(t,q,j,y,b,variants[o]);assert np.array_equal(y,gold)
     write(f,dict(id=row['id'],band=row['band'],opt=o,arm=names[j],rep=rep,rank=rank,batch=b,ns=d[0],prep=d[1]))
print('quota OK')

