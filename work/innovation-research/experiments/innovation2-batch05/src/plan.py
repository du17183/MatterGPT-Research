from assess import *
from pathlib import Path
def schedule(phase,arms):
 gen=random.Random(572892);gen.shuffle(arms)
 panels=[(u,k) for k in range(1 if phase=='formal' else 2) for u in rosters() if u.startswith(phase+'-')]
 order=[]
 for j,(group,k) in enumerate(panels):
  i=j*max(1,len(arms)//len(panels))%len(arms)
  order.extend([group,n,k] for n in (arms[i:]+arms[:i]))
 return order
def plan():
 rows=[screen(k) for k in (0,1)]
 assert all(len(s)==22 for s in rows)
 speed=['I11','I12'];reliability=names[14:17]
 full=[n for n in names if n not in reliability and (all(s[n]['admit'] for s in rows) if n in speed else any(s[n]['admit'] for s in rows))]
 def metric(n,k):return sum(s[n][k] for s in rows)
 def ranking(n):
  return (metric(n,'native_valid')-metric(n,'native_strict_graph_duplicates'),metric(n,'topology_eligible'),-read(A/f'{n}-cuda.json')['nll'])
 other=[n for n in names if n not in full+speed+reliability and metric(n,'native_valid')>=metric('six','native_valid') and metric(n,'routed_changes')>0]
 diag=sorted(other,key=ranking,reverse=True)[:2]
 controls=['fixed','rawsix','six','S2','mle']
 order=schedule('dev',controls+full+diag)
 save(B/'config/selected.json',dict(full=full,diagnostic=diag,controls=controls,order=order))
 print('promote',full,'diagnose',diag,'controls',controls)
 for n in ['six','mle']+names:
  if n in reliability:continue
  print(n,[metric(n,k) for k in ['native_valid','topology_eligible','native_strict_graph_duplicates','routed_changes']],rows[0][n].get('equal_kv'),rows[1][n].get('equal_kv'))
if __name__=='__main__':plan()
