from bridge import *
from fingerprint import color
P=Path(os.environ['P']);D=Path(os.environ['G'])
def digest_s(p):return hashlib.sha256(batch(p)[4].tobytes()).hexdigest()
out=[]
for p in [*sorted(P.glob('raw/abi/*.bin')),*sorted(P.glob('raw/blind_abi/*.bin'))]:
 out.append(dict(id=p.stem,slot=digest_s(p),case='prior',color=color(batch(p)[4])))
for f in sorted((P/'raw/gen').glob('*.nbf')):
 p=D/'build'/'old.bin'
 begin(0,p)
 res=run_gfnff_helper(f.read_text())
 stats=finish()
 out.append(dict(id=f.stem,slot=digest_s(p),case='old_generate',color=color(batch(p)[4])))
assert len(out)==166
assert [x['slot'] for x in out]==[x['slot'] for x in read(D/'raw/slot_check.json')[:166]]
save(D/'raw/old_colors.json',out);print('ok')

