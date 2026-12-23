from roster import *
P=Path(os.environ['P'])
for path in [Path(os.environ['R'])/'outputs/B3_Special_20261218/config/roster.json',F/'config/locked-inputs.json',Path(os.environ['R'])/'outputs/B3_Rescue_20261222/config/roster.json',P/'config/roster.json']:
 for row in read(path):
  excluded.add(key(row['formula']));ids.add(row['id'])
for r in read(P/'raw/generated.json'):ids.add(r['composition'])
out=[]
for b,a in old.items():
 valid=[r for r in a if r['id'] not in ids and key(r['formula']) not in excluded]
 print(b,len(valid))
 for r in valid[:16]:
  out.append({k:r[k] for k in ['id','formula','raw','natoms']}|dict(band=b))
  excluded.add(key(r['formula']));ids.add(r['id'])
assert len(out)==len(set(key(r['formula']) for r in out))==48
(C/'roster.json').write_text(json.dumps(out,indent=1))

