from bridge import *
from pathlib import Path
import hashlib,sys
sys.path.insert(0,str(Path(os.environ['Z'])/'ref'))
from fingerprint import color
G=Path(os.environ['G']);D=Path(os.environ['Z'])/'replication'
prior=read(G/'raw/slot_check.json')
seen={r['slot'] for r in prior}
colors={r['color'] for r in read(G/'raw/old_colors.json')}
for f in (G/'data/abi').glob('*.bin'):colors.add(color(batch(f)[4]))
for item in read(Path(os.environ['Z'])/'config/admission.json'):
 if 'slot' in item:seen.add(item['slot']);colors.add(item['color'])
out=[];decoder=core.SLICES(relax_model='none')
for row in read(D/'config/roster.json'):
 uid=row['id'];a=dict(id=uid,band=row['band'],natoms=row['natoms'])
 print('begin',uid,flush=True)
 try:
  decoder.from_SLICES(row['raw'],strategy=4,fix_duplicate_edge=True)
  nb=decoder.get_nbf_blist()[0]
 except Exception as e:
  out.append(a|dict(status='entry',reason=repr(e)));continue
 f=D/'data/abi'/(uid+'.bin')
 begin(0,f)
 try:r=run_gfnff_helper(nb)
 except Exception as e:
  out.append(a|dict(status='helper',reason=repr(e)));continue
 finally:c=finish()
 n,w,h,at,x,y=batch(f)
 assert n==c['calls'] and w==42
 sig=hashlib.sha256(x.tobytes()).hexdigest();col=color(x)
 z=a|dict(status='repeat' if sig in seen else 'kept',n=n,slot=sig,color=col,fresh=col not in colors,raw_hash=hashlib.sha256(nb.encode()).hexdigest(),native=hashlib.sha256(y[:,1:].tobytes()).hexdigest(),out=list(signature(r)))
 seen.add(sig);colors.add(col);out.append(z)
 print('end',uid,n,z['status'],z['fresh'],flush=True)
save(D/'config/admission.json',out)

