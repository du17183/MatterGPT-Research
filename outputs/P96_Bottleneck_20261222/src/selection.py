from roster import *
for r in read(Path(os.environ['B'])/'config/roster.json'):
 excluded.add(key(r['formula']));ids.add(r['id'])
for r in read(F/'config/locked-inputs.json'):
 excluded.add(key(r['formula']));ids.add(r['id'])
for r in read(Path(os.environ['OLD'])/'config/roster.json'):
 excluded.add(key(r['formula']));ids.add(r['id'])
out=[]
for b,(low,hi) in zip("SML",[(3,5),(7,10),(12,18)]):
 valid=[x for x in old[b] if x['id'] not in ids and key(x['formula']) not in excluded and low<=next(i for i,u in enumerate(x['raw'].split()) if u.isdecimal())-9<=hi]
 print(b,len(valid));assert len(valid)>=6
 for row in valid[:6]:
  out.append(row|dict(raw=' '.join(row['raw'].split())))
assert len({key(r['formula']) for r in out})==18
assert len(set(r['id'] for r in out))==18
rng=random.Random(229726)
plan=[]
for rep in range(3):
 order=list(range(len(out)));rng.shuffle(order)
 for i in order:
  arms=['Ref','Walk','Stop','One','Join','Index'];rng.shuffle(arms)
  for a in arms:plan.append(dict(i=i,rep=rep,protocol='native',arm=a))
order=list(range(len(out)));rng.shuffle(order)
for i in order:
 arms=['Ref','Join'];rng.shuffle(arms)
 for a in arms:plan.append(dict(i=i,rep=0,protocol='hard',arm=a))
for name,v in [('roster',out),('order',plan),('exclusion',dict(files=sorted(files),excluded_formulas=len(excluded),excluded_ids=len(ids)))]:
 (C/(name+'.json')).write_text(json.dumps(v,indent=1))
print([(r['id'],r['band'],r['natoms']) for r in out])
