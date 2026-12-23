"""At whole triple boundaries only. Compare timing of necessary bounds. No model calls."""
from base13 import *
from profile13 import Forest,add,sub,subgroup
def replay(s):
 words=s.split();i0=next((i for i,x in enumerate(words) if x.isdecimal()),len(words))
 n=sum(x in elements for x in words[:i0])
 if n==0 or i0+3>len(words):return dict(check='NO_COMPLETE_EDGES',deadline='',rank='',connect='',coverage='')
 k=(len(words)-i0)//3
 _,edges=unpack(' '.join(words[:i0+3*k]));assert len(edges)==k
 f=Forest(n);h=();di=();seen=set();first={key:0 for key in ['deadline','rank','connect','coverage']}
 for i,(u,v,*t) in enumerate(edges,1):
  seen.update((u,v)); t=tuple(t);a,p=f.find(u);b,z=f.find(v)
  if a==b and di!=(1,1,1):
   diff=add(t,sub(p,z))
   if any(diff):h,di=subgroup((*h,diff))
  f.insert((u,v,t))
  assert len(f.basis)==len(di)
  left=415-i0-3*i;k0=f.components-1
  for name,lb in dict(deadline=k0+3-di.count(1),rank=k0+3-len(di),connect=k0,coverage=(n-len(seen)+1)//2).items():
   if not first[name] and 3*lb+1>left:first[name]=i
 return dict(check='OK',**first)
ss=read(R/'sequences.json')
records=list(rows(R/'ledger.csv'))
for z in records:
 if z['native']=='1':continue
 file=E/z['exp']/'raw'/z['run']
 led=file.with_name(file.name+'-generate')/'proposal-ledger'/(z['pool'][-3:]+'.json')
 q=(read(led)['proposals'] if z['exp'].startswith('innovation2-batch') and led.exists() else read(file/z['pool']/'queue.json'))[int(z['idx'])]
 s=q['slices'];assert sha(s)==z['sha']
 ss[z['sha']]=s
results={};g={r['sha']:r for r in rows(D/'graphs.csv')}
for h,s in ss.items():
 # A single edge reduces each lower bound by at most one. No earlier negative slack if nonnegative at terminal.
 if h in g and not int(g[h]['impossible']):continue
 results[h]=replay(s)
out=[]
for i,z in enumerate(records,2):
 h=z['sha']
 if h not in results:continue
 a=results[h]
 out.append(dict(ledger_row=i,sha=h,native=z['native'],terminal=z['source_status'],receipt=z['receipt'],**a))
save(D/'deadlines.csv',out)
print(Counter((x['native'],x['terminal'],x['check'],bool(x['deadline']),bool(x['rank']),bool(x['connect']),bool(x['coverage'])) for x in out))
print('earlier',Counter((x['native'],x['terminal']) for x in out if x['deadline'] and (not x['rank'] or x['deadline']<x['rank'])))
print('connected lag',Counter((x['native'],x['terminal']) for x in out if x['deadline'] and (not x['connect'] or x['deadline']<x['connect'])))
print(len(out))
