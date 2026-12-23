from catalog import *
def audit_timeout():
 folder=A/'live-formal-a-0-six'
 assert not (folder/'runtime.json').exists()
 assert 'exit status 124' in (B/'logs/series.log').read_text()
 trace=read(folder/'resident_workers/shared/ready.json')
 queued=0;missing=[];val=[]
 for pool in sorted(folder.glob('pool_???')):
  q=read(pool/'queue.json')
  for j,m in enumerate(q):
   queued+=1
   done=pool/f'draw-{j:03d}.runtime.json'
   if done.exists():continue
   step=pool/f'draw-{j:03d}'
   missing.append(dict(pool=pool.name,slot=j,request=m['request_id'],pre=(step/'before_relax.json').exists(),receipt=(step/'receipt.json').exists()))
 lines=(B/'logs/formal-a-watch.log').read_text().splitlines()
 for line in lines:
  a=line.split()
  if len(a)==8 and a[0]==str(trace['workers']['2']):val.append((float(a[2]),int(a[3]),a[4]))
 assert len(missing)==1 and len(val)>1
 result=dict(timeout=180,exitcode=124,queue=queued,missing=missing,complete_pools=len(list(folder.glob('pool_*/pipeline_result.json'))),worker=trace['workers']['2'],peak_sampled_gib=max(v[1] for v in val)/2**20,measurements=val,status='BLOCKED',throughput=None)
 save(A/'timeout.json',result)
 print(result['missing'],result['peak_sampled_gib'])
if __name__=='__main__':audit_timeout()
if __name__=='__main__':
 from pymatgen.core import Structure
 import numpy as np
 out=[]
 for p in sorted((A/'live-formal-a-0-six/pool_000').glob('draw-*/before_relax.json')):
  obj=Structure.from_dict(read(p))
  q=np.array(obj.distance_matrix);np.fill_diagonal(q,np.inf)
  out.append(dict(request=p.parent.name,volume=obj.volume,n_sites=len(obj),pbc_min=float(q.min()),pre_sha=hashlib.sha256(p.read_bytes()).hexdigest()))
 for x,y in zip(out,read(A/'a-pre-geometry.json'),strict=True):
  assert x['pre_sha']==y['pre_sha'] and abs(x['pbc_min']-y['pbc_min'])<1.e-8
 print('pre-relax check',out)
