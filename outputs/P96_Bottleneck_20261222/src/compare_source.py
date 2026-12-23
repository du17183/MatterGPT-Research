import json,re,hashlib
from pathlib import Path
manifest={}
for label,path in [('old',Path('build/ref/src/gfnff_ini2.f90')),('new',Path('build/upstream_rings.f90'))]:
 t=path.read_text();z={}
 for fn in ['chkrng','getring36','ssort']:
  w='function' if fn=='chkrng' else 'subroutine'
  r=re.search(r'(?ism)^\s*(?:logical )?'+w+' '+fn+r'\(.*?end '+w+' '+fn,t)
  if r:
   s=''.join(l.split('!')[0].strip().lower().replace(' ','') for l in r[0].splitlines())
   z[fn]=hashlib.sha256(s.encode()).hexdigest()
 manifest[label]=dict(file=hashlib.sha256(path.read_bytes()).hexdigest(),stripped=z)
print(manifest)
Path('results/upstream.json').write_text(json.dumps(manifest,indent=2))
