"""Only after the preregistered timeout. Complete untouched groups without replacing A."""
from series import *
lock=(B/'logs/series.lock').open('a')
fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
assert read(A/'confirm-verdict.json')['I11']['go']
assert not (root('formal-a',0,'six')/'runtime.json').exists()
assert 'exit status 124' in (B/'logs/series.log').read_text()
for j,b in enumerate(g for g in rosters() if g.startswith('formal-')):
 if j==0:continue
 rr=['I11','ancestor'];random.Random(58000+j).shuffle(rr)
 seq=rr+controls;random.Random(211+j).shuffle(seq)
 seq.insert(0,seq.pop(seq.index("six")))
 for n in seq:execute(b,0,n)
 audit()
save(A/'formal-incomplete.json',dict(status='BLOCKED',reason='formal-a:six runtime timeout with no end-to-end score',complete=['formal-'+c for c in 'bcdef'],formal_go=False))
print('released')
