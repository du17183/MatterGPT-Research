"""Decompose the difference to fixed fast at the candidate and target level."""
from factors import *
def main():
 t=formal_rows(rows());changes=[];distinct=[]
 for z,g in t.items():
  bl,k=z.split(':');k=int(k)
  a,b=root(bl,k,'auto'),root(bl,k,'fixed')
  raw=read(A/f'audit-{bl}-{k}.json')['targets']
  for i in range(8):
   rel=f'pool_{i:03d}';l=read(a.with_name(a.name+'-generate')/f'proposal-ledger/{i:03d}.json')
   h,j=[next(e for e in raw if e['arm']==n and e['i']==i) for n in ('auto','fixed')]
   assert h['target']==j['target']
   dims=['unique','valid','joint','gap','eform']
   old,new=[read(p/rel/'queue.json') for p in (b,a)]
   selected=l['selected']
   rec=dict(block=bl,k=k,pool=i,case=h['target'],load=g['six']['load'],selected=' '.join(map(str,selected)),extras=sum(idx>=3 for idx in selected),same_order=[a['slices'] for a in new]==[a['slices'] for a in old])
   for q in dims:rec.update({q+'_fixed':j[q],q+'_auto':h[q],q+'_delta':h[q]-j[q]})
   changes.append(rec)
   for name,rr in [('fixed',b),('auto',a)]:
    pp=rr/rel;obj=read(pp/'pools.json')[0]['rows'] if (pp/'pools.json').exists() else []
    for m,row in enumerate(obj):
     distinct.append(dict(block=bl,k=k,pool=i,case=h['target'],arm=name,slot=m,proposal=m if name=='fixed' else selected[m],valid=row['valid'],joint=row['joint'],eform_hit=row['eform_hit'],gap_hit=row['gap_hit'],cif=row['cif_sha'],e3=row['e3']))
  for q in dims:assert sum(a[q+'_delta'] for a in changes[-8:])==g['auto'][q]-g['fixed'][q]
 savecsv('delivery_delta.csv',changes)
 savecsv('slot_origin.csv',distinct)
 bad=[a for a in changes if any(a[q+'_delta']<0 for q in dims)]
 print('targets',len(changes),'any_local_loss',len(bad),'unchanged_matched_slices',sum(c['same_order'] for c in changes))
if __name__=='__main__':main()
