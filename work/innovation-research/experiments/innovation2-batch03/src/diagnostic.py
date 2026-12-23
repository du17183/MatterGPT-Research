"""Only complete the two untouched panels after a formal rejection. Never revise the verdict."""
from series import *
before=(A/'formal-verdict.json').read_bytes()
assert read(A/'formal-verdict.json')['I11']['early']=='strict group failure formal-d'
lock=(B/'logs/series.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
for j,b in enumerate([g for g in rosters() if g.startswith('formal-')]):
 if j<4:continue
 assert b in ('formal-e','formal-f')
 order=controls.copy();random.Random(211+j).shuffle(order)
 for n in order+['I11']:execute(b,0,n)
 result=audit()
assert before==(A/'formal-verdict.json').read_bytes()
assert not check(result,'formal','I11')['go']
save(A/'formal-diagnostic.json',dict(gate=check(result,'formal','I11'),supplement=['formal-e','formal-f'],verdict_sha=hashlib.sha256(before).hexdigest()))
print('released')
