from prepare import *
from extension import allmp
import traceback
def inspect(d):
 eligible=[x for x in map(json.loads,(A/('records_x.jsonl' if d=='X' else 'records.jsonl')).open()) if x['domain']==d]
 sought={r['id']:r for r in eligible if r['error'].startswith(('AssertionError','ValueError min('))}
 inp=source()if d=='J' else allmp()
 for r in inp:
  k=r['jid'if d=='J'else'id']
  if k not in sought:continue
  v=sought.pop(k);u=r['atoms'];assert v['digest']==sh(json.dumps(u,sort_keys=True).encode())
  note=dict(domain=d,id=k,reason=v['error'],retest='unresolved',edges='',max_image='')
  try:
   s=Structure(u['lattice_mat'],u['elements'],u['coords'],coords_are_cartesian=u['cartesian'])
   a,e,h,t=eng.structure2crystal_graph_rep(s)
   note['edges']=len(e);note['max_image']=int(np.max(abs(h),initial=0))
   if not h.size:note['retest']='empty'
   elif note['max_image']>1:note['retest']='translation outside [-1,1]'
  except Exception as ex:note['retest']=type(ex).__name__+' '+str(ex)[:80]
  yield note
  if not sought:break
 assert not sought
if __name__=='__main__':
 lines=[x for d in 'JX'for x in inspect(d)]
 emit(R/'input_exceptions.csv',lines)
 print(collections.Counter((x['domain'],x['retest']) for x in lines))
