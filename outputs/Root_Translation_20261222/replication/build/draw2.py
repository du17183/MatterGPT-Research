from roster import *
import sys,zipfile,random
from collections import Counter
G=Path(os.environ['G']);P=Path(os.environ['P'])
sys.path.insert(0,str(E/'innovation2-q01-oracle/src'))
from seal import key as formula,convert,eligible
for g in old.values():
 for r in g:ids.add(r['id']);excluded.add(formula(r['raw']))
for p in [Path(os.environ['B'])/'config/roster.json',Path(os.environ['R'])/'outputs/B3_Rescue_20261222/config/roster.json',P/'config/roster.json',G/'config/roster.json',Path(os.environ['Z'])/'config/roster.json']:
 for r in read(p):ids.add(r['id']);excluded.add(formula(r['raw']))
for r in read(P/'raw/generated.json'):ids.add(r['composition']);excluded.add(formula(r['text']))
archive=E/'innovation2-q01-oracle/data/jarvis-dft-3d-2021.zip'
digest=hashlib.sha256(archive.read_bytes()).hexdigest()
assert digest==read(F/'config/exclusion.json')['archive_sha']
with zipfile.ZipFile(archive) as z, z.open('jdft_3d-8-18-2021.json') as f:records=json.load(f)
v=read(E/'innovation2-wave8/config/c2-snapshot.json')['stoi']
print('history',len(ids),len(excluded))
random.Random(731928).shuffle(records)
out=[];counts=Counter()
(C/'exclude.json').write_text(json.dumps(dict(archive=digest,ids=sorted(ids),formula=sorted(excluded))))
for i,r in enumerate(records):
 els=r['atoms']['elements'];m=len(els)
 band=next((k for k,(low,hi) in zip('SML',[(3,5),(7,10),(12,18)]) if low<=m<=hi),None)
 if not band or counts[band]==24 or r['jid'] in ids or len(set(els))<2 or not set(els)<=v.keys():continue
 comp=formula(' '.join(els))
 if comp in excluded:continue
 e,g=r['formation_energy_peratom'],r['optb88vdw_bandgap']
 if not (isinstance(e,(int,float)) and -3.5<e<.25 and isinstance(g,(int,float)) and 0<=g<=6):continue
 row=convert(r)
 if not row or not eligible(row) or not set(row['raw'].split())<=v.keys() or formula(row['raw'])!=comp:continue
 counts[band]+=1;ids.add(r['jid']);excluded.add(comp)
 out.append(dict(id=r['jid'],raw=row['raw'],natoms=m,formula=comp,band=band,index=i))
 print(len(out),band,r['jid'],flush=True)
 if len(out)==72:break
assert len(out)==72
(C/'roster.json').write_text(json.dumps(out,indent=1))

