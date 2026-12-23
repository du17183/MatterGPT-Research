from bridge import *
from dev import name
from collections import Counter
import random
j=Path(os.environ['E'])/'innovation2-contention-ceiling/raw'
dec=core.SLICES(relax_model='none');rng=random.Random(229731)
items=[];out=Path('raw/gen');out.mkdir(exist_ok=True)
for b in 'abcdef':
 for p in sorted((j/('r1-'+b+'-b6g2')).glob('pool_*')):
  for r in read(p/'queue.json'):
   f=p/f"draw-{r['draw']:03d}"/'gfnff_probe.json'
   hist=read(f)['calls'] if f.exists() else []
   status='NO_PROBE';nbf='';key=r['request_id'];orig=''
   if hist:
    assert len(hist)==1
    orig=hist[0]['nbf_sha256']
    dec.from_SLICES(r['slices'],strategy=4,fix_duplicate_edge=True)
    nbf=dec.get_nbf_blist()[0]
    status='EXACT' if sha(nbf.encode())==orig else 'MISMATCH'
   items.append(dict(group=b,id=key,composition=r['target_id'],seed=r['reconstruction_seed'],text=r['slices'],input_sha=sha(r['slices'].encode()),nbf_sha=sha(nbf.encode()),original=orig,status=status,file=str(f.relative_to(j))))
   if status=='EXACT':(out/(key+'.nbf')).write_text(nbf)
save(Path('raw/generated.json'),items);print(len(items),Counter(i['status'] for i in items),flush=True)
assert len(set(i['id'] for i in items))==len(items)
rng.shuffle(items)
with open('raw/transfer.csv','w') as log:
 for ix,row in enumerate(items):
  if row['status']!='EXACT':continue
  x=(out/(row['id']+'.nbf')).read_text();a=[0,2,4,5];rng.shuffle(a);ref=None
  for i in a:
   begin(i);t=clock();r=run_gfnff_helper(x);dt=clock()-t;stats=finish()
   sig=signature(r)
   if ref is None:ref=sig
   record(log,dict(group=row['group'],id=row['id'],composition=row['composition'],arm=name[i],seconds=dt,checks='/'.join(sig),same=int(sig==ref),**stats))
   log.flush();assert sig==ref and not stats['fallback'] and stats['calls']==int(x.split()[0])
  if ix%16==0:print(ix,flush=True)
