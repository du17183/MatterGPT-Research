"""Descriptive checks only. The gates in protocol.json are unchanged."""
from paths14 import *
Z=B/'results'
roster={x['structure_group']:x for v in range(3) for x in read(C/f'roster-{v}.json')}
assert len(roster)==24
slots=list(rows(Z/'slots.csv'))
table=[]
for arm in read(C/'protocol.json')['live']:
 for nonzero in (False,True):
  group=[r for r in slots if r['arm']==arm and (roster[r['target']]['gap']>0)==nonzero]
  table.append(dict(arm=arm,nonzero=nonzero,n_comp=len({r['target'] for r in group}),slots=len(group),**{k:sum(r[k]=='True' for r in group) for k in ['valid','gap_hit','joint','eform_hit']}))
dumpcsv(Z/'gap_strata.csv',table)
tr=list(rows(Z/'steps.csv'));diag=[]
for a in read(C/'protocol.json')['live'][1:]:
 for step in (8,16,32):
  q=[r for r in tr if int(r['steps'])==step and r['arm']==a]
  assert len(q)==2
  diag.append(dict(arm=a,steps=step,**{k:sum(int(r[k]) for r in q) for k in ['count','raw_valid','c2','native_bool','native_parse','eligible']},gen=sum(float(r['gen']) for r in q)))
dumpcsv(Z/'steps_pooled.csv',diag)
for x in sorted(R.glob('live-*-*-*/runtime.json')):
 assert read(x)['workers']==6
dumpcsv(Z/'external_links.csv',(dict(link=str(x.relative_to(B)),destination=str(x.readlink())) for x in sorted(R.rglob('*')) if x.is_symlink()))
print('Gap and validation summaries OK')
