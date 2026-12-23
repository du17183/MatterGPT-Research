from base13 import *
import logging,io,warnings,tempfile
from contextlib import contextmanager
@contextmanager
def fdlog(row,key):
 old=os.dup(2)
 with tempfile.TemporaryFile() as fp:
  try:
   os.dup2(fp.fileno(),2); yield
  finally:
   os.dup2(old,2);os.close(old);fp.seek(0);row[key]=fp.read().decode(errors="replace")
from contextlib import redirect_stdout,redirect_stderr
warnings.filterwarnings('ignore')
sys.path.insert(0,str(E/'innovation2-wave8/src'))
from grammar_snapshot import original
g,_=original(E.parent,REF)
from pymatgen.core import Structure,Element
from slices.core import SLICES
from slices.tobascco_net import Net
enc=SLICES(graph_method='econnn',relax_model='none')
alt=SLICES(graph_method='crystalnn',relax_model='none')
def key(ed,m):
 return Counter(min((m[u],m[v],x,y,z),(m[v],m[u],-x,-y,-z)) for u,v,x,y,z in ed)
def rational(net):
 w=net.cycle_rep;c=net.cycle
 assert np.array_equal(w,w.astype(int)) and np.array_equal(c,c.astype(int))
 w=w.astype(int);c=c.astype(int); vectors=list(map(tuple,w.tolist()))
 di=smith(w); cert=certificate(vectors);assert verify(vectors,cert)
 hits=[]
 for axis,e in enumerate(np.eye(3,dtype=int)):
  null=Matrix(np.vstack((e,w)).T.tolist()).nullspace()
  ok=[]
  for i,x in enumerate(null):
   if abs(x[0])!=1:continue
   y=Matrix(c.T.tolist())*(-x[0]*x[1:,0])
   if any(y) and all(t.is_integer for t in y):ok.append(i)
  hits.append(ok)
 return dict(smith=di,axes=hits,exact_scan=all(hits),cycle_rep=vectors,hnf_cert=cert)
def inspect(task):
 r,raw,qr,flags=task
 group=r['group'];text=[textof(v) for v in r['views']];h=raw['cif']
 assert sha(h)==r['cif_sha256'] and raw['material_id']==r['material']
 aux={}
 with fdlog(aux,'read'):s=Structure.from_str(h,fmt='cif'); assert s.is_ordered and np.isfinite(s.frac_coords).all() and s.volume>0
 with fdlog(aux,'econ'):a,e,j,sg=enc.structure2crystal_graph_rep(s)
 st=' '.join(enc.get_slices_by_strategy(4,[Element.from_Z(int(i)).symbol for i in a],e,j,sg).split())
 assert st==text[0],group
 atoms,ed=unpack(st);n=len(atoms);ident=list(range(n))
 base=key(ed,ident);assert key(np.column_stack([e,j]).tolist(),ident)==base
 gg,lift,di=exact(n,ed);typ=kind(len(gg),di)
 assert [len(gg),len(di),math.prod(di) if len(di)==3 else 0]==list(map(int,[qr['components'],qr['cycle_rank'],qr['index_if_rank3']]))
 altobs={}
 try:
  with fdlog(aux,'alternative'):aa,ee,jj,_=alt.structure2crystal_graph_rep(s)
  zz,ll,dd=exact(len(aa),np.column_stack([ee,jj]))
  altobs=dict(status=kind(len(zz),dd),nodes=len(aa),edges=len(ee),components=len(zz),smith=dd,lift=ll)
 except Exception as ex:altobs=dict(status='UNKNOWN',error=repr(ex))
 vs=[]
 for i,tx in enumerate(text):
  at,es=unpack(tx);m=ident if i==0 else r['witness'][i-1]['old_to_new']
  assert sorted(m)==ident and [at[k] for k in m]==atoms and key(es,[m.index(k) for k in ident])==base
  buf=io.StringIO(); logging.basicConfig(stream=buf,force=True,level=logging.ERROR)
  with redirect_stdout(buf),redirect_stderr(buf):
   assert g.native(tx)
   log=buf.getvalue().lower()
   fl=[int('obtain the lattice basis' in log),int('independent cocycle basis' in log),int(bool(log))]
   assert fl==flags[i],(group,i,log,flags[i])
   x,v=g.parser.convert_graph()
   assert key(np.column_stack((g.parser.edge_indices,v)).tolist(),ident)==key(es,ident)
   net=Net(x,dim=3);net.voltage=v; net.simple_cycle_basis()
   lb=net.get_lattice_basis();co=net.get_cocycle_basis()
   assert (lb!=1)==bool(fl[0])
   diag=rational(net) if typ=='unit' else {}
  vs.append(dict(hash=sha(tx),native=True,log=log,lattice=lb,cocycle=str(co)[:40],flags=fl,**diag))
 row=dict(group=group,material=r['material'],source=r['source_row'],cif_sha256=sha(h),sites=len(s),volume_A3=s.volume,min_pair_A=float(s.distance_matrix[np.triu_indices(len(s),1)].min()) if len(s)>1 else 'NA',ordered=1,reencode_identical=1,inverse_multiset_OK=3,C2_rejected=0,native_rejected=0,n=n,edges=len(ed),components=len(gg),per_component_smith=json.dumps([z['smith_invariants'] for z in gg]),pooled_smith=str(di),lift=lift,code=typ if typ!='unit' else ('unit_warning' if int(qr['any_log']) else 'P104_only'),alternate_CrystalNN=altobs['status'],lattice_log=''.join(str(x[0]) for x in flags),cocycle_log=''.join(str(x[1]) for x in flags),exact_scan=''.join(str(int(x['exact_scan'])) if 'exact_scan' in x else '-' for x in vs),historical_caution=qr['historical_caution'])
 row.update(fd_read=len(aux['read'].splitlines()),fd_econ=len(aux['econ'].splitlines()),fd_alt=len(aux['alternative'].splitlines()))
 return dict(row=row,components=gg,views=vs,alt=altobs,stderr=aux)
if __name__=='__main__':
 iso={x['group']:x for x in rows(T/'data/quarantine.csv')}
 source=list(rows(Q/'data/mp20-public-train.csv'));tasks=[];tot=Counter()
 for r,(id0,stats,f),(id1,ok,nt,nd) in zip(lines(T/'data/views.jsonl'),lines(T/'raw/numerical_flags.jsonl'),lines(T/'raw/native_replay.jsonl'),strict=True):
  assert id0==id1==r['group'] and ok==[True]*3
  tot.update(dict(groups=1,views=len(ok),log=any(a[2] for a in f),nonunit=stats!=[1,3,1],viewlogs=sum(a[2] for a in f)))
  if id0 in iso: tasks.append((r,source[int(r['source_row'].split(':')[-1])],iso[id0],f))
  else:assert stats==[1,3,1] and not any(a[2] for a in f)
 print(tot,len(tasks));assert len(tasks)==771
 with (R/'sources.tmp').open('w') as out, ProcessPoolExecutor(10) as pool:
  for j,u in enumerate(pool.map(inspect,tasks,chunksize=3)):
   print(json.dumps(u),file=out)
   if j%100==0: print(j,u['row']['code'])
 (R/'sources.tmp').replace(R/'sources.jsonl')
 print('done')
