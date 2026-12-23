from bridge import *
import hashlib
P=Path(os.environ['P'])
out=[];D=Path(os.environ['G'])
def digest_s(p):return hashlib.sha256(batch(p)[4].tobytes()).hexdigest()
for p in [*sorted(P.glob('raw/abi/*.bin')),*sorted(P.glob('raw/blind_abi/*.bin'))]:
 out.append(dict(id=p.stem,slot=digest_s(p),case='prior'))
for f in sorted((P/'raw/gen').glob('*.nbf')):
 p=D/'build'/'old.bin'
 begin(0,p)
 res=run_gfnff_helper(f.read_text())
 stats=finish()
 out.append(dict(id=f.stem,slot=digest_s(p),case='old_generate'))
assert len(out)==166
seen=set(x['slot'] for x in out)
for c in read(D/'raw/crystals.json'):
 if c['reason']=='OK' and c['hash'] in seen:print('PREVIOUS',c['id'])
 out.append(dict(id=c['id'],slot=c['hash'],case='new_'+c['reason']))
save(D/'raw/slot_check.json',out)
print('done',len(out))

