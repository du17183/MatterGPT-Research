from bridge import *
import traceback,hashlib
P=Path(os.environ['P'])
def sha256(b):return hashlib.sha256(b).hexdigest()
dec=core.SLICES(relax_model='none')
seen=set(sha256(f.read_bytes()) for f in [*P.glob('raw/gen/*.nbf'),*P.glob('raw/profile/*.nbf'),*P.glob('raw/trial/*.nbf')])
graphs={sha256(batch(p)[4].tobytes()) for p in [*P.glob('raw/abi/*.bin'),*P.glob('raw/blind_abi/*.bin')]}
out=[]
for row in read(D/'config/roster.json'):
 uid=row['id'];p=D/'data/abi'/(uid+'.bin')
 z=dict(id=uid,band=row['band'],natoms=row['natoms'])
 try:
  dec.from_SLICES(row['raw'],strategy=4,fix_duplicate_edge=True)
  nbf=dec.get_nbf_blist()[0]
 except Exception as e:
  print(uid,type(e),repr(e));out.append(z|dict(reason=repr(e)));continue
 sig=sha256(nbf.encode())
 if sig in seen:out.append(z|dict(reason='seen_nbf'));continue
 seen.add(sig)
 begin(0,p)
 try:res=run_gfnff_helper(nbf)
 except Exception as e:
  print(uid,repr(e));out.append(z|dict(reason=repr(e)));continue
 finally:stats=finish()
 n,w,h,at,x,y=batch(p)
 assert w==42 and stats['calls']==n
 keyhash=sha256(x.tobytes())
 reason='seen_slots' if keyhash in graphs else 'OK'
 graphs.add(keyhash)
 out.append(z|dict(n=n,w=w,reason=reason,hash=keyhash,nbf=sig,outputs=list(signature(res))))
 print(uid,n,int(x[:,-1].max()),reason,flush=True)
save(D/'raw/crystals.json',out)

