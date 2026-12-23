"""Recompute published effects using only the portable numeric evidence."""
import csv,json,statistics,collections
from pathlib import Path
g=Path(__file__).resolve().parents[1]
def rows(f):return list(csv.DictReader(open(g/'outputs/Thesis_R5_Linux/evidence'/(f+'.csv'),encoding='utf-8-sig')))
def check(name,val,target):
 print('%s %.6f%%'%(name,val))
 assert round(val,2)==target,(name,val,target)
for p,t in [('native',7.05),('hard',5.14)]:
 a=[r for r in rows('p406pairs') if r['protocol']==p]
 assert len(a)==58
 assert sum(r['trajectory_exact']=='True' and r['cif_bytes_exact']=='True' for r in a)>=51
 check('P406 '+p,100*(1-sum(float(r['b3_seconds']) for r in a)/sum(float(r['serial_seconds']) for r in a)),t)
for f,p,ref,test,v in [('W46','native','A1','A5',6.16),('W46','hard','A1','A5',4.44),('fixed','fixed','G','B',28.07)]:
 a=collections.defaultdict(list)
 for r in rows(f+'blocks'):
  if r['protocol']==p:a[r['id'],r['arm']].append(float(r['wall_s']))
 ids={i for i,j in a}
 x,y=[sum(statistics.median(a[i,k]) for i in ids)for k in [ref,test]]
 print(f,len(ids));check(f+' '+p,100*(1-y/x),v)
def block(s):return json.loads((g/'work/innovation-research/experiments'/('innovation2-'+s)/'raw/blocks.json').read_text())
def rate(rows,k):return 60*sum(v[k]['unique']for v in rows)/sum(v[k]['seconds']for v in rows)
for i in range(2):
 for p in 'abcdef':
  a=block('i11-factorial')['formal-'+p+':'+str(i)]
  u,v=a['fixed'],a['auto']
  assert all(v[k]>=u[k]for k in ['valid','eform','gap','joint'])
  increase=100*(rate([a],'auto')/rate([a],'fixed')-1)
  assert increase>10
  print('I11',p.upper()+str(i+1),round(increase,3))
for name,n,c,t,target in [('wave48',18,'jit','auto',3.14),('wave49',24,'S0','S3',2.60),('wave49',24,'S0','S2',2.83)]:
 a=list(block(name).values());assert len(a)==n
 check(name+' '+c+' vs '+t,100*(rate(a,t)/rate(a,c)-1),target)
d=rows('d4blocks')
def mean(k,c):return statistics.mean(float(i[k])for i in d if i['cell']==c)
assert len(d)==768
check('D4 mean distance',100*(mean('geometry','D')/mean('geometry','C')-1),52.60)
check('D4 uniqueness delta (pp)',100*(mean('unique_ratio','D')-mean('unique_ratio','C')),4.95)
print('EVIDENCE PASS')
