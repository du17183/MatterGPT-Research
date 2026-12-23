"""Trace raw validity and upstream losses, without altering gates."""
from common15 import *
props=list(rows(J/'proposals.csv'));pool=list(rows(J/'pools.csv'));slots=list(rows(J/'slots.csv'))
meta={r['target']:r for r in rows(F/'panel.csv')}
arms=read(K/'protocol.json')['arms'];xx=[]
for a in arms:
 for g in ('all','reference','hard','simple','medium','binary_repeat','complex_multi','large'):
  def ok(t):return t['arm']==a and g in ('all',meta[t['target']]['panel'],meta[t['target']]['group'])
  pp=[x for x in props if ok(x)];v=[x for x in pool if ok(x)];ss=[x for x in slots if ok(x)]
  loss=Counter(z['outcome'] for z in ss)
  assert len(pp)==len(v)*6==len(ss)*2
  rec=Counter()
  for r in pp:
   if int(r['missing'])>0:rec['miss']+=1
   elif r['native_parse']=='False':rec['reject_other']+=1
   elif int(r['components'])!=1:rec['not_connected']+=1
   elif int(r['winding_rank'])<3:rec['rank']+=1
   else:rec['eligible']+=1
  assert rec['eligible']==sum(int(t['eligible']) for t in v)
  n=sum(int(z['unique']) for z in v);valid=sum(int(z['reasonable']) for z in v)
  assert sum(loss.values())==len(ss)
  xx.append(dict(arm=a,group=g,pools=len(v),**{k:rec[k] for k in ['miss','reject_other','not_connected','rank','eligible']},failed_pools=sum(not r['delivered'] for r in v),short=sum(int(z['native_parse'])<3 for z in v),uncovered_nodes=sum(int(z['missing']) for z in pp),
   slots=len(ss),filtered=loss['GENERATION_FILTER'],recon_nonreasonable=len(ss)-loss['GENERATION_FILTER']-valid,duplicate=valid-n,unique=n,numeric=loss['NUMERIC_FAILURE'],collapse=loss['CELL_COLLAPSE'],family=loss['PARAMETERIZED_FAMILY']))
dumpcsv(J/'losses.csv',xx)
links=[]
for z in sorted(L.rglob('*')):
 if z.is_symlink():links.append(dict(path=str(z.relative_to(Q)),target=os.readlink(z)))
if links:dumpcsv(J/'external_links.csv',links)
time=[]
for b in rows(J/'blocks.csv'):
 v=[z for z in pool if all(b[k]==z[k] for k in ['arm','seed','block'])]
 assert len(v)==8
 r=read(L/f"live-{b['block']}-{b['k']}-{b['arm']}/runtime.json")
 last=max((float(z['delivered']) for z in v if z['delivered']),default=r['start'])-r['start']
 time.append(dict(arm=b['arm'],block=b['block'],seed=b['seed'],charged=float(b['cold']),last_d4=last,delta=float(b['cold'])-last,empty=sum(not t['delivered'] for t in v)))
dumpcsv(J/'timing_checks.csv',time)
print('max failed tail',max(z['delta'] for z in time),'links',len(links))
for a in arms:
 print(a,next(x for x in xx if x['arm']==a and x['group']=='all'))
