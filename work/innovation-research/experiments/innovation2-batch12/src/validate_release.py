from pathlib import Path
import hashlib,tarfile,sys
digest=lambda a:hashlib.sha256(a).hexdigest()
path=Path(sys.argv[1]);base='innovation2-batch12/'
with tarfile.open(path,'r|gz') as tf:
 found={}
 for m in tf:
  if not m.isfile():continue
  assert m.name.startswith(base)
  b=tf.extractfile(m).read()
  k=m.name[len(base):]
  if k=='Batch12_SHA256SUMS':
   expected={n:v for v,n in (x.split('  ',1) for x in b.decode().splitlines())}
  else:
   assert k not in found
   found[k]=digest(b)
assert found==expected
print('Verified archive',len(found),'payload files',sum(k.endswith('.md') and k.startswith('Batch12_') for k in found),'reports')
