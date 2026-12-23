from audit import *
fields='intersection row_queries anchors leaves z_blocks y_blocks'.split()
def examine(op,fc,lens,g,box):
 sig=np.zeros(6,np.int64)
 result=cpp(op,fc,np.asarray(lens,np.int32),g,box,sig)
 assert result==scalar(op,fc,lens,g,box.tolist())
 return dict(possible=int(result),**dict(zip(fields,map(int,sig))))
def compare(stage):
 tasks,pts=data(stage);m=freeze();c=collections.Counter();out=[]
 m._get_reduced_istructure.cache_clear()
 warm={};hits=set();cold={}
 for idx,s in pts.items():
  before=m._get_reduced_istructure.cache_info().hits
  warm[idx]=prepare(m,{0:s})[0]
  if m._get_reduced_istructure.cache_info().hits>before:hits.add(idx)
 for idx,s in pts.items():
  m._get_reduced_istructure.cache_clear()
  orig=prepare(m,{0:s})[0];cold[idx]=orig;grp,g=groups(s)
  lat=s.lattice.get_niggli_reduced_lattice();z=info(lat)
  for arm in ['SCL','TCL','DCL','oldD']:
   r=build(s,arm,m,c);v=r.ensure(c)
   assert len(orig)==len(v)==r.n and list(v.species)==list(orig.species)
   for a,b in [(orig.lattice.matrix,v.lattice.matrix),(orig.frac_coords,v.frac_coords)]:
    assert a.dtype==b.dtype and a.shape==b.shape and a.tobytes()==b.tobytes(),(stage,idx,g,arm)
  rec=dict(stage=stage,sha=idx,g=g,n=len(s),m=len(grp[0]),n_final=len(orig),shrank=int(len(orig)<len(s)),hnf=len(tables[g][0]) if g in tables else 0)
  u=warm[idx]
  rec.update(warm_hit=int(idx in hits),warm_identical=int(orig.lattice.matrix.tobytes()==u.lattice.matrix.tobytes() and orig.frac_coords.tobytes()==u.frac_coords.tobytes() and list(orig.species)==list(u.species)),
             max_lattice_delta=float(abs(u.lattice.matrix-orig.lattice.matrix).max()),max_frac_delta=float(abs(u.frac_coords-orig.frac_coords).max()) if len(u)==len(orig) else 'unknown')
  assert rec['warm_identical'] or rec['warm_hit']
  for op in 'STD':
   if g in tables:
    fc,lens=ensure_array(s,lat,grp,op)
    sig=examine(op,fc,lens,g,z[13:16])
    if not sig['possible']:assert len(orig)==len(s)
   else:sig=dict(possible=int(g!=1),**dict.fromkeys(fields,0))
   rec.update({op+'_'+k:x for k,x in sig.items()})
  assert rec['T_possible']==rec['D_possible']>=rec['S_possible']
  if g in tables:assert rec['D_possible']==explicit(s,lat,z,grp[0],g)
  out.append(rec)
 emit(R/(stage+'_operations.csv'),out)
 pairs=read(R/(stage+'_truth.csv'))
 mism=collections.Counter()
 for key,obj in [('cold',cold),('warm',warm)]:
  cache={}
  for r in pairs:
   a,b=r['a'],r['b']
   for i,j,col in [(a,b,'ab'),(b,a,'ba')]:
    if (i,j) not in cache:cache[i,j]=int(baseline(m,obj[i],obj[j]))
    mism[key]+=int(cache[i,j]!=int(r[col]))
 print(stage,'warm hits',len(hits),'warm divergence',sum(1-x['warm_identical']for x in out),'flag mismatch',dict(mism),flush=True)
 assert not sum(mism.values())
 print(stage,len(out),'objects x4 OK' ,collections.Counter(x['g']for x in out),flush=True)
def synthetic():
 rng=np.random.default_rng(151223);out=[]
 for g in tables:
  for i in range(75):
   box=np.full(3,20.);fc=np.zeros((g,3))
   if i==0:kind='reject';fc[:,0]=np.arange(g)/(5000*g)
   elif i==1:kind='positive';fc[:,2]=np.arange(g)/g
   elif i<11:
    kind='boundary';fc[:,2]=np.arange(g)/g;fc[1:,2]+=.25/box[2]+(i-6)*1.e-7
   else:
    kind='random';fc[:]=rng.uniform(-1,2,(g,3));box[:]=rng.uniform(3,100,3)
   vals={op:examine(op,fc,[g],g,box) for op in 'STD'}
   assert vals['T']['possible']==vals['D']['possible']>=vals['S']['possible']
   if i==0:
    assert not vals['D']['possible'] and vals['D']['leaves']==sum(d*d for d in range(2,g+1)if g%d==0)
    assert vals['T']['leaves']==len(tables[g][0])
   if i==1:assert all(v['possible']for v in vals.values())
   out.extend(dict(g=g,kind=kind,i=i,op=op,h=len(tables[g][0]),**sig)for op,sig in vals.items())
 emit(R/'synthetic.csv',out)
 print('synthetic kernel cases',len(out)//3,flush=True)
if __name__=='__main__':
 pin();verify();synthetic()
 for s in sys.argv[1:]:compare(s)
