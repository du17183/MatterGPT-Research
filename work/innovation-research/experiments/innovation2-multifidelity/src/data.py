"""Two dated snapshots. Only export old labels and new covariates until the release gate."""
from panels import *
V='f9e0a3309f0000d5de1ec9e49c93963109ea45e63f451103f8f6595d2eabf7f5'
oldsets=['dev','confirm','test']
def newer():
 p=Path(os.getenv('NEW_ZIP',A/'jarvis2025.zip'));assert sha(p.read_bytes())==V
 with zipfile.ZipFile(p) as z:return json.load(z.open('jdft_3d-9-24-2025.json'))
def dielectric(v):
 def get(k):
  u=v.get(k);return u if type(u) in (float,int) and math.isfinite(u) else ''
 return dict(id=v['jid'],**{k:get(k) for k in ['epsx','epsy','epsz']})
def olddata():
 d=source();by={v['jid']:v for v in d}
 for n in ['reference']+oldsets:
  rows=read(A/(n+'.csv'));m={r['id']:float(r['mbj'])for r in read(A/(n+'_labels.csv'))}
  for r in rows:
   v=by[r['id']];assert str(key(v['atoms']['elements']))==r['formula'] and float(r['opt'])==v['optb88vdw_bandgap'] and m[r['id']]==v['mbj_bandgap']
  emit(A/(n+'_eps.csv'),[dielectric(by[r['id']]) for r in rows])
def split():
 assert not (A/'fresh_labels.csv').exists()
 d=source();ids={v['jid']for v in d};f={key(v['atoms']['elements'])for v in d};systems={tuple(dict(v))for v in f};del d
 a=load(E/'innovation2-batch15/data/excluded.json')
 banned={tuple(map(tuple,v))for v in a['formula']};banid=set(a['jid'])
 seen={r['system']for p in oldsets+['reference','unused']for r in read(A/(p+'.csv'))}
 d=newer();jid=collections.Counter(v['jid']for v in d)
 eligible={};stats=collections.Counter()
 for v in d:
  i=v['jid']
  if jid[i]!=1 or not paired(v):continue
  stats['unique_paired']+=1
  if i in ids or i in banid:continue
  stats['id_new']+=1
  c=key(v['atoms']['elements']);s=tuple(dict(c));k='-'.join(s)
  if c in f:continue
  stats['formula_new']+=1
  if k in seen or c in banned:continue
  stats['also_not_excluded']+=1
  if any(not math.isfinite(float(v[t]))for t in ['density','formation_energy_peratom','spg_number']):continue
  r=dict(id=i,formula=str(c),system=k,atom=len(v['atoms']['elements']),spg=int(v['spg_number']),density=float(v['density']),energy=v['formation_energy_peratom'],opt=v['optb88vdw_bandgap'],novel=int(s not in systems))
  if k not in eligible or H('mf-rep/'+i)<H('mf-rep/'+eligible[k]['id']):eligible[k]=r
 by={v['jid']:v for v in d}
 rows=[];unused=[]
 for fresh in [1,0]:
  seq=sorted((r for r in eligible.values() if r['novel']==fresh),key=lambda r:H('mf-sys/'+r['system']))
  stats['new_system' if fresh else 'known_system_new_formula']=len(seq)
  m=len(seq)//36*36
  unused.extend(seq[m:])
  for pool in group(seq[:m]):
   j=len(rows)//6
   for b,r in enumerate(pool):rows.append(dict(pool=j,slot=b,target=1+(j%6)/2,**r))
 assert len(rows)==len({r['system'] for r in rows}) and not set(r['system']for r in rows)&seen
 stats.update(n=len(rows),blocks=len(rows)//36,strict=sum(r['novel']for r in rows),dropped_tail=len(unused))
 emit(A/'fresh.csv',rows);emit(A/'remainder.csv',unused)
 emit(A/'fresh_eps.csv',[dielectric(by[r['id']]) for r in rows])
 np.save(A/'fresh.npy',np.stack([feature(r)[1] for r in rows]))
 save(A/'split.json',dict(sha25=V,sha21='03e5af365067117d97c73b83fc74b86f79cdba4cc592b346f5aa2209a24c3925',excluded=sha((E/'innovation2-batch15/data/excluded.json').read_bytes()),counts=stats));print(stats)
def release():
 check('screen.sha256');check('sealed.sha256')
 assert not (A/'fresh_labels.csv').exists() and load(R/'upper.json')['release']
 d={v['jid']:v for v in newer()};out=[]
 for r in read(A/'fresh.csv'):
  v=d[r['id']]
  assert str(key(v['atoms']['elements']))==r['formula'] and v['optb88vdw_bandgap']==float(r['opt'])
  out.append(dict(id=r['id'],mbj=v['mbj_bandgap']))
 emit(A/'fresh_labels.csv',out);print('Released',len(out))
if __name__=='__main__':
 for n in sys.argv[1:]:{'old':olddata,'split':split,'release':release}[n]()
