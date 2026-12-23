from shared import *
def main():
 from pymatgen.analysis.structure_matcher import StructureMatcher
 from pymatgen.core import Structure
 cfg=dict(ltol=.2,stol=.3,angle_tol=5,primitive_cell=True,scale=True,attempt_supercell=False)
 mr=StructureMatcher(**cfg)
 manifest={r.split()[1].removeprefix('./'):r.split()[0] for r in (PP/'original.sha256').read_text().splitlines()}
 for f in PP.rglob('*'):
  if f.is_file() and f.name!='original.sha256':assert sha(f.read_bytes())==manifest[str(f.relative_to(PP))]
 p=lib();small=banks()['First'];refs={r['id']:r for r in get(D/'templates.json')}
 meta={r['id']:r['material'] for r in get(D/'reference_identity.json')}
 formulas={q['id']:q['formula'] for q in get(D/'external_queries.json')}
 old={r['target']:r for r in read(R/'attribution.csv') if r['data']=='JV' and r['bank']=='First'}
 assert len(formulas)==len(old)==512
 coords=jarvis(formulas)
 log=defaultdict(list)
 for r in read(R/'transfer_matches.csv'):
  bank,m=r['arm'].split('_');assert int(r['hit'])==int(r['forward'])*int(r['reverse'])
  log[bank,r['target'],m].append(r)
 def slots(b,q,m):
  v=log[b,q,m];assert [int(x['rank'])for x in v]==list(range(1,7));return v
 def hit(b,q,m):return max(int(x['hit']) for x in slots(b,q,m))
 panels=[];caps=[]
 for bank in [*banks()]:
  a=[]
  for t,f in formulas.items():
   y={m:hit(bank,t,m) for m in ['B1','B2','B3ref','U']};delta=y['U']-y['B3ref']
   if bank=='First':
    assert all(y[m]==int(old[t][m]) for m in y)
   rec=dict(target=t,bank=bank,formula=format_f(f),fold=fold(f),**y,delta=delta,direction=event(delta))
   panels.append(rec);a.append(list(y.values()))
  z=np.array(a);cap=stats(z[:,2],z[:,3],int(z.sum(0).max()))
  caps.append(dict(bank=bank,B1=int(z[:,0].sum()),B2=int(z[:,1].sum()),**cap))
 emit(OUT/'jv_outcomes.csv',panels)
 mp=defaultdict(list)
 for r in read(R/'matches.csv'):
  if r['arm'] in ['B1','B2','B3ref','U']:mp[r['size'],r['target'],r['arm']].append(int(r['match']))
 mpy=[]
 for sz in ['1000','4000']:
  a=[]
  for r in get(D/'queries.json'):
   t=str(r['id']);y={m:max(mp[sz,t,m]) for m in ['B1','B2','B3ref','U']}
   if sz=='1000':mpy.append(dict(target=t,bank='First',**y,delta=y['U']-y['B3ref']))
   a.append(list(y.values()))
  z=np.array(a);caps.append(dict(bank='MP'+sz,B1=int(z[:,0].sum()),B2=int(z[:,1].sum()),**stats(z[:,2],z[:,3],int(z.sum(0).max()))))
 emit(OUT/'mp_outcomes.csv',mpy);emit(OUT/'ceilings.csv',caps)
 y9=np.array([r['delta']for r in panels if r['bank']!='All']).reshape(9,512)
 base=sum(r['C']for r in caps[:9]);upper=base+int(np.maximum(0,y9.sum(0)).sum())
 save(OUT/'bank_bounds.json',dict(denominator=512*9,total_C=base,total_U=sum(r['U']for r in caps[:9]),binary_oracle=sum(r['oracle']for r in caps[:9]),invariant_formula_oracle=upper,
    formula_oracle_pct_vs_C=100*(upper-base)/base,required_vs_C=need(base),both_signs=int(((y9.max(0)>0)&(y9.min(0)<0)).sum())))
 candidates=[];cases=[];check=[];cache={}
 for z in get(R/'transfer_shortlist.json'):
  q=z['id'];f=formulas[q];els=tuple(sorted(f));delta=hit('First',q,'U')-hit('First',q,'B3ref')
  raw=coords[q];assert reduced(raw['elements'])==f
  target=Structure(raw['lattice_mat'],raw['elements'],raw['coords'],coords_are_cartesian=raw['cartesian'])
  expected={};pool={};detail={}
  # independently rebuild both frozen rankings from donor geometry
  b=sorted(v for i in small for v in p.direct(p.byid[i],els,f))
  u=sorted(v for i in small if (v:=p.lift(p.byid[i],els,f)) is not None)
  base=p.select(b);separate=p.select([o for o in u if not p.is_direct(o)],base)
  choices={'B3ref':separate,'U':p.select(u)}
  for name,arm in choices.items():
   assert [dict(donor=o[2],labels=list(o[3])) for o in arm]==z['arms']['First_'+name]
   for j,row in enumerate(slots('First',q,name)):
    if j>=len(arm):
     assert row['status']=='EMPTY';continue
    o=arm[j];i=o[2];lab=o[3];t=refs[i]
    syms=[lab[k]for k in p.byid[i][4]]
    assert reduced(syms)==f
    h=sha(json.dumps([q,i,syms]).encode());assert h==row['key']
    if h not in cache:
     s=Structure(t['lattice'],syms,t['xyz'])
     cache[h]=(int(mr.fit(s,target)),int(mr.fit(target,s)))
    assert cache[h]==(int(row['forward']),int(row['reverse']))
    a,bk=cache[h]
    check.append(dict(target=q,method=name,rank=j+1,material=meta[i],id=i,forward=a,reverse=bk,key=h,hit=a*bk))
  if not delta:continue
  win,lose=('U','B3ref') if delta>0 else ('B3ref','U')
  assert len(base)==len(separate)==len(choices['U'])==6
  other=u if lose=='U' else b
  ranks={p.ckey(v):j+1 for j,v in enumerate(other)}
  lost=[o for o in choices[lose]]
  labels=[];explain=[];hits=[]
  for j,(o,row) in enumerate(zip(choices[win],slots('First',q,win))):
   if row['hit']!='1':continue
   i=o[2];k=p.ckey(o);assert k not in [p.ckey(a) for a in lost]
   src=p.byid[i];pairs=set(zip(src[3],o[3]));split=len(pairs)>len(set(src[3]));merge=len(pairs)>len(set(o[3]))
   shape=('split+merge' if split and merge else 'split' if split else 'merge' if merge else 'bijection')
   same_src=next((x for x in other if x[2]==i),None)
   if k not in ranks:
    if lose=='B3ref':
     assert not p.is_direct(o)
     why='full_excludes_nonbijective'
    else:
     assert same_src is not None
     assert same_src[0]<=o[0]+1e-10
     why='donor_min_tie' if same_src[0]==o[0] else 'donor_min_lower'
   else:
    same=any(v[4]==o[4] and v<o for v in lost)
    prefix=[v for v in other[:ranks[k]-1] if v[4]!=o[4]]
    many=len({v[4] for v in prefix})>=6
    why='rank_and_signature' if same and many else 'signature' if same else 'rank'
    assert same or many or ranks[k]>6
   labels.append(shape);explain.append(why);hits.append(str(j+1))
   candidates.append(dict(target=q,formula=format_f(f),direction=event(delta),winner=win,rank=j+1,
    donor=i,material=meta[i],donor_formula=format_f(src[-1]),assignment=' '.join(f'{a}->{y}*{c}' for a,y,c in zip(src[3],o[3],src[2])),change=shape,mean=o[0],worst=o[1],lost_family_rank=ranks.get(k,''),loser_same_source_min=same_src[0] if same_src else '',blocked=why,key=row['key']))
  ds=y9[:,list(formulas).index(q)]
  cases.append(dict(target=q,formula=format_f(f),direction=event(delta),C_hit=int(delta<0),U_hit=int(delta>0),hit_positions='|'.join(hits),winning_assignment_types='|'.join(labels),causes='|'.join(sorted(set(explain))),
    C_donors='|'.join(meta[v[2]]for v in separate),U_donors='|'.join(meta[v[2]]for v in choices['U']),shared=len(set(map(p.ckey,separate))&set(map(p.ckey,choices['U']))),
    wins_random8=int((ds[1:]>0).sum()),losses_random8=int((ds[1:]<0).sum()),delta_all=hit('All',q,'U')-hit('All',q,'B3ref')))
 emit(OUT/'reverified.csv',check);emit(OUT/'cases61.csv',cases);emit(OUT/'winning_assignments.csv',candidates)
 assert Counter(x['direction']for x in cases)=={'GAIN':13,'LOSS':48}
 print('fresh directional matches checked',len(check),len(cache),'distinct assignments')
 print('target reasons',Counter((x['direction'],x['causes'])for x in cases))
 print('assignment reasons',Counter((x['direction'],x['change'],x['blocked'])for x in candidates))
 print('case types',Counter((x['direction'],x['winning_assignment_types'])for x in cases))
 print(get(OUT/'bank_bounds.json'))
if __name__=='__main__':main()
