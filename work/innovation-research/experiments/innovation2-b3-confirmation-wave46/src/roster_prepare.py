from pathlib import Path
p=Path(__file__).resolve().parents[1]
z=p.parent/'innovation2-b3-reuse-wave45/src'
s=(z/'roster45.py').read_text().replace('45027193','46050271').replace('>=36','>=72').replace('>=16 for z','>=28 for z').replace('first sixteen','first 28 with source and encoded sites within band')
s=s.replace("prior.update(w44)", """prior.update(w44)
old45=E/'innovation2-b3-reuse-wave45/config'
prior.update({tuple(tuple(z) for z in row) for row in read(old45/'prior.json')})
prior.update({key(r['raw']) for g in read(old45/'candidate-order.json').values() for r in g})
prior.update({key(r['raw']) for r in read(old45/'locked-inputs.json')})""")
(p/'src/roster46.py').write_text(s)
a=(z/'inputs45.py').read_text().split('rng=random.Random')[0].replace('n==16','n==28').replace('==48','==84')
(p/'src/admit46.py').write_text(a)
