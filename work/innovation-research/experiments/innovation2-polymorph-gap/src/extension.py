"""Optional single archive replication, with the supplied material identifiers, gap fields and Hubbard flags."""
from intake import *
import sys,orjson
def decode(row):
 try:return orjson.loads(row)
 except orjson.JSONDecodeError:return json.loads(row)
def allmp():
 z=A/'mp2020.zip'
 with zipfile.ZipFile(z)as f,f.open('all_mp.json')as g:
  assert f.getinfo('all_mp.json').CRC==2791828358 and f.getinfo('all_mp.json').file_size==2979391860
  buf=b'';n=0
  while True:
   t=g.read(4<<20)
   if not t:break
   buf+=t
   if not n and buf.startswith(b'['):buf=buf[1:]
   pos=0
   while True:
    end=buf.find(b'}, {"id":',pos)
    if end<0:break
    yield decode(buf[pos:end+1]);n+=1;pos=end+3
   buf=buf[pos:]
   assert len(buf)<48<<20
  yield decode(buf.rstrip()[:-1])
def unpack():
 ban,_,mp=old()
 j=[r for r in map(json.loads,(A/'records.jsonl').open()) if r['domain']=='J']
 jfs={r['formula']for r in j};mps={syskey(k) for k in mp};jes={r['el']for r in j}
 mid={r['material_id'] for r in rows(E/'innovation2-q09/data/mp20-public-train.csv')}
 vocab=set(read(E/'innovation2-wave8/config/c2-snapshot.json')['elements'])
 groups=collections.defaultdict(list);audit=collections.Counter();cnt=collections.Counter()
 for r in allmp():
  audit['all']+=1
  i=r['id'];a=r.get('atoms');cnt[i]+=1
  if not isinstance(a,dict)or len(a['elements'])>20 or not set(a['elements'])<=vocab:continue
  audit['supported']+=1
  if r['material_id']!=i or i in mid or not r.get('is_compatible') or r.get('is_hubbard') is not False or any(float(v)!=0 for v in (r.get('hubbards') or {}).values()):continue
  gap=r.get('band_gap')
  if not isinstance(gap,(float,int))or not math.isfinite(gap)or gap<0:continue
  audit['eligible_label']+=1
  k=key(a['elements'])
  if k in ban or txt(k) in jfs:continue
  audit['novel']+=1
  groups[k].append(dict(domain='X',id=i,el=syskey(k),formula=txt(k),external_el=syskey(k)not in mps|jes,raw=a,original_phase=r['spacegroup']['crystal_system'],digest=sh(json.dumps(a,sort_keys=True).encode())))
 print(audit,flush=True)
 from prepare import makegroup,ProcessPoolExecutor
 jobs=[]
 for k in sorted(groups):
  v=sorted([r for r in groups[k]if cnt[r['id']]==1],key=lambda x:x['id'])
  if len(v)>1:jobs.append(('J',v))
 print('X groups',len(jobs),'rows',sum(len(r)for _,r in jobs),flush=True)
 audit.update(Xgroups=len(jobs),Xrows=sum(len(r)for _,r in jobs))
 rr=[];pr=[]
 with ProcessPoolExecutor(12) as ex:
  for i,(u,p)in enumerate(ex.map(makegroup,jobs,chunksize=3)):
   rr+=u;pr+=p
   if i%500==0:print('X',i,collections.Counter(r['error']for r in rr).most_common(5),flush=True)
 # makegroup's first argument selects the external geometry decoder only.
 for t in pr:t['domain']='X'
 assert all(r['domain']=='X'for r in rr)
 save(A/'x_census.json',dict(stats=audit,sha=sh((A/'mp2020.zip').read_bytes()),errors=collections.Counter(r['error']for r in rr)))
 with (A/'records_x.jsonl').open('w')as f:
  for r in rr:print(json.dumps(r,separators=(',',':')),file=f)
 emit(A/'match_x.csv',pr)
if __name__=='__main__':unpack()
