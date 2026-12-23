from pathlib import Path
import hashlib,json,numpy as np,csv
def get(f):return json.loads(Path(f).read_text())
def sha(x):return hashlib.sha256(x.tobytes()).hexdigest()
h=get('config/historical.json');ids=set(h['ids']);slots=set(h['slots']);forms=set(map(str,h['formula']))
rows=get('config/roster.json')
assert len(rows)==60 and rows==get("config/MP.json")+get('config/AX.json')
admitted=0;tags=0
for db in get('config/sources.json'):
 roster=get('config/'+db+'.json')
 recs=get('config/'+db+'_admit.json')
 assert [(x['id'],x['B']) for x in recs]==[(x['id'],n)for x in roster for n in (8,18,27,36,64)]
 for item in roster:
  assert item['id'] not in ids and str(item['formula']) not in forms
  ids.add(item['id']);forms.add(str(item['formula']))
  p=Path('downloads')/item['file']
  if db=='AX':assert item['id'][3:] in {r['id'] for r in get(p)['data']}
  else:assert item['id'] in {r['material_id'] for r in csv.DictReader(p.open())}
 for q in recs:
  f=Path('data/abi')/(q['uid']+'.bin')
  a=np.fromfile(f,np.int32);n,w,z=map(int,a[:3]);assert w==42 and z==1
  y=a[n+3+n*w:].reshape(n,221)
  assert sha(a[3+n:3+n+n*w])==q['slot'] and sha(y[:,1:])==q['native']
  assert np.array_equal(y[:,0],np.arange(1,n+1))
  assert len(set(q['tags']))==n and min(q['tags'])>=0 and max(q['tags'])<q['B']*q['p']
  assert q['status']==('repeat' if q['slot'] in slots else 'keep')
  slots.add(q['slot']);admitted+=q['status']=='keep';tags+=1
print('verified',len(rows),'sources',tags,'observations',admitted,'unique graphs')

