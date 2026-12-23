from catalog import *
from pymatgen.core import Structure
R=B/'raw';O=B/'results'
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,allow_nan=False,separators=(',',':'))+'\n')
def emit(p,z):
 with p.open('w',newline='') as f:
  w=csv.DictWriter(f,list(z[0]));w.writeheader();w.writerows(z)
def getform(obj):return formula([v.specie.symbol for v in obj])
def main():
 oldids=set();oldsha=set();oldf=set()
 for s in ['b14','q01']:
  x=j(R/(s+'_structures.json'))
  oldids.update(v['target'] for v in j(R/(s+'_tasks.json')))
  oldsha.update(x);oldf.update(getform(Structure.from_dict(st)) for st in x.values())
 q=E/'innovation2-batch15'
 reg={p.split()[1].removeprefix('./'):p.split()[0] for p in (q/'Batch15_SHA256SUMS').read_text().splitlines() if p}
 def verify(f):
  h=sha(f.read_bytes());assert reg[str(f.relative_to(q))]==h;return h
 verify(q/'results/e3_pairs.csv');verify(q/'data/panel.csv')
 data=rows(q/'results/e3_pairs.csv');pan=rows(q/'data/panel.csv')
 idx={r['target']:tuple(sorted(ast.literal_eval(r['formula']))) for r in pan}
 pos=collections.Counter();st={};ts=[];provenance=[];bform=set()
 for z in data:
  for side,arm in [('left','A3'),('right',z['control'])]:
   i=int(z[side+'_slot']);f=q/'raw'/f"live-{z['block']}-{z['k']}-{arm}"/f"pool_{int(z['i']):03d}"/f"draw-{i:03d}/p96/structures/0000.json"
   h=z[side+'_sha']
   if h not in st:
    assert verify(f)==h;st[h]=j(f)
    ff=getform(Structure.from_dict(st[h]))
    assert ff==idx[z['target']];bform.add(ff)
    provenance.append(dict(tag=z['target'],sha=h,path=str(f.relative_to(E))))
  ts.append(dict(target=z['target'],seed=int(z['seed']),arm=z['control'],i=int(z['left_slot']),j=int(z['right_slot']),a=z['left_sha'],b=z['right_sha'],decision=z['decision']))
  pos[z['target']]+=1
 assert len(ts)==2823 and not(set(st)&oldsha or set(idx)&oldids)
 save(R/'b15_tasks.json',ts);save(R/'b15_structures.json',st)
 emit(R/'b15_sources.csv',provenance);emit(R/'b15_all_targets.csv',[dict(**v,pairs=pos[v['target']])for v in pan])
 m=dict(b15_target_count=len(pan),active=len(pos),b15_structures=len(st),b15_pairs=len(ts),target_overlap=len(oldids&set(idx)),sha_overlap=len(set(st)&oldsha),formula_overlap=len(oldf&set(idx.values())),oldform_count=len(oldf))
 print(m,flush=True)
 groups,md=systems();sup=sorted((f for f,g in groups.items() if len(g)>=2),key=lambda f:sha(('D-library-20261215/'+repr(f)).encode()))
 assert len(sup)==2253
 forbidden={tuple(dict(f)) for f in oldf|set(idx.values())}
 assert not forbidden&{tuple(dict(f))for f in sup}
 items={};tasks=[];docs=[];tags=[];sizes=[]
 for rank,f in enumerate(sup,1):
  group=sorted(groups[f],key=lambda v:v['jid']);ids=[]
  sysid='-'.join(dict(f));tag=' '.join(f'{x}{c}'for x,c in f)
  for v in group:
   r=v['atoms'];s=Structure(r['lattice_mat'],r['elements'],r['coords'],coords_are_cartesian=r['cartesian'])
   assert getform(s)==f and s.is_ordered
   h=sha(json.dumps(s.as_dict(),sort_keys=True).encode());ids.append(h)
   items[h]=s.as_dict()
   g=math.gcd(*collections.Counter(r['elements']).values())
   docs.append(dict(rank=rank,tag=tag,system=sysid,jid=v['jid'],n=len(s),g=g,sha=h))
  tags.append(dict(rank=rank,tag=tag,system=sysid,records=len(ids),pairs=math.comb(len(ids),2)))
  for i,k in itertools.combinations(range(len(ids)),2):tasks.append(dict(target=tag,seed=0,arm='catalog',i=i,j=k,a=ids[i],b=ids[k]))
  if rank in (64,256,1024,2253):sizes.append(dict(buckets=rank,structures=len(docs),unique_hash=len(items),pairs=len(tasks),systems=len(set(x['system']for x in tags))))
 assert len(set(items)&(oldsha|set(st)))==0
 save(R/'ext_structures.json',items);save(R/'ext_tasks.json',tasks);emit(R/'ext_sources.csv',docs);emit(R/'ext_groups.csv',tags);emit(R/'ext_sizes.csv',sizes)
 md.update(eligible_groups=len(sup),overlap_active_system=0,positions=len(docs),pairs=len(tasks),composition_system_count=sizes[-1]['systems'])
 save(R/'source_audit.json',dict(b15=m,catalog=md))
 print(md);print(sizes)
if __name__=='__main__':main()
