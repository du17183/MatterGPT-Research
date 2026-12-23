from bridge import *
from dev import name
# Untimed duplicate pass. Save the reference output and compare every integer.
folder=D/'raw/trial';d=D/'raw/blind_abi';d.mkdir(exist_ok=True)
frozen=read(D/'config/roster.json')
eligible={f.stem for f in folder.glob("*.nbf")}
assert eligible and eligible=={r["id"] for r in (read(p) for p in folder.glob("0*/receipt.json")) if r["ring"]["calls"]}
with open('raw/blind_roots.csv','w') as log:
 for row in frozen:
  key=row["id"]
  if key not in eligible:continue
  x=(folder/(key+'.nbf')).read_text()
  for a,tag in enumerate(name):
   out=d/(key+'.bin') if a==0 else D/'build/check.bin'
   begin(a,out);r=run_gfnff_helper(x);stats=finish()
   n,w,h,at,p,y=batch(out)
   if a==0:z=y.copy();z0=p.copy();s=signature(r)
   assert np.array_equal(z0,p)
   record(log,dict(id=key,arm=tag,n=n,miss=np.count_nonzero(y!=z),gfn_equal=int(signature(r)==s),**stats))
   log.flush();assert np.array_equal(y,z) and signature(r)==s and stats['fallback']==0
  print(key,n,flush=True)
