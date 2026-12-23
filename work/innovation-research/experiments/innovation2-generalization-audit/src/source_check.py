"""Reread archived source CIFs to localize native stderr and verify assignments reproduced."""
from common import *
from concurrent.futures import ProcessPoolExecutor
import sources,tempfile
def one(z):
 old=os.dup(2)
 with tempfile.TemporaryFile() as tmp:
  try:
   os.dup2(tmp.fileno(),2)
   v=sources.extract(z)
  finally:os.dup2(old,2);os.close(old)
  tmp.seek(0);msg=tmp.read().decode(errors='replace')
 assert v==archive[z['id']]
 return dict(id=z['id'],material=z['material'],msg=msg,reproduced=True)
if __name__=='__main__':
 sources.table=source();archive={t['id']:t for t in get(D/'templates.json')}
 with ProcessPoolExecutor(8) as pool:rows=list(pool.map(one,get(D/'reference_identity.json'),chunksize=12))
 warnings=[x for x in rows if x['msg']]
 print(len(rows),'verified',warnings)
 save(R/'source_diagnostics.json',dict(verified=len(rows),warnings=warnings))
