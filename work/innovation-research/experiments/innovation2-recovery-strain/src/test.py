from metric import *
import inspect
def locks():
 for f in ['screen','shape','blind']:check(f+'.sha256')
 assert load(R/'shape.json')['release'] and not load(R/'screen.json')['release']
 ex=read(A/'exclusion.csv');bank=read(A/'reference.csv')
 assert not {r['system']for r in ex} & {r['system']for r in bank}
 assert not {r['system']for r in ex if r['stage']=='45'} & {r['system']for r in ex if r['stage']=='46'}
 assert not {r['id']for r in ex}&{r['id']for r in bank}
def prepare():
 locks()
 if not (A/'W46_input.json').exists():pack(46)
 sets=[read(A/f'W{stage}_manifest.csv')for stage in [45,46]]
 for k in ['system','formula','id','native_sha','reference_sha']:assert not set(t[k]for t in sets[0]) & set(t[k]for t in sets[1])
 print('W46 IDs',len(sets[1]),'systems',len(set(t['system'] for t in sets[1])))
def predict():
 locks()
 inp=load(A/'W46_input.json')
 assert len(inp)==84 and {r['id']for r in inp}=={r['id']for r in read(A/'exclusion.csv')if r['stage']=='46'}
 bank=Profiles();pred=[];constant=load(R/'screen.json')['best_fixed']
 for r in inp:
  p=methods(Structure.from_dict(r['structure']),bank,constant)
  pred.append(dict(id=r['id'],system=r['system'],band=r['band'],**p))
 save(R/'predictions.json',pred)
 print('prediction lock',sha((R/'predictions.json').read_bytes()),flush=True)
def evaluate():
 locks();check('predictions.sha256')
 inp=load(A/'W46_input.json');y=load(A/'W46_truth.json');pred=load(R/'predictions.json')
 assert len(pred)==len(inp)==len(y)==84
 out=[]
 for r,t,p in zip(inp,y,pred):
  assert r['id']==t['id']==p['id']
  s=Structure.from_dict(r['structure']);ref=Structure.from_dict(t['reference'])
  for name,q in p['arms'].items():
   M=np.array(q['output']);v=apply(s,M)if not np.array_equal(I,M)else s.copy()
   assert v.composition==s.composition and np.array_equal(v.frac_coords,s.frac_coords)
   assert valid(v)==q['valid']
   a,b=pair(strict(),v,ref);u,w=pair(standard(),v,ref)
   try:
    with warnings.catch_warnings():
     warnings.simplefilter('ignore')
     z=Structure.from_str(v.to(fmt='cif'),fmt='cif',primitive=False)
    cif=int(z.composition==v.composition and len(v)==len(z))
   except Exception:cif=0
   out.append(dict(**{k:x for k,x in p.items()if k not in ['arms','evidence']},arm=name,**{k:x for k,x in q.items()if k not in ['M','output']},
     strict_ab=a,strict_ba=b,match=a*b,p65_ab=u,p65_ba=w,p65=u*w,cif=cif,logerr=abs(math.log(v.volume/ref.volume))))
 emit(R/'w46_scores.csv',out)
def statistics():
 rows=read(R/'w46_scores.csv');ids=sorted(set(t['id']for t in rows));arms=list(dict.fromkeys(t['arm']for t in rows))
 assert len(ids)==84 and len(rows)==84*9
 def stats(data):
  tab=[]
  for k in arms:
   rr=[r for r in data if r['arm']==k]
   s={f:sum(int(r[f])for r in rr)for f in ['match','p65','valid','cif','raw_valid','backoff']}
   tab.append(dict(arm=k,n=len(rr),**s,mean_logerr=np.mean([float(r['logerr'])for r in rr]),inversions=sum(int(r['invert'])>0 for r in rr),violations=sum(int(r['margin_fail'])>0 for r in rr),clipped=sum(float(r['alpha'])<1-1.e-7 for r in rr)))
  return tab
 tab=stats(rows)
 emit(R/'w46_summary.csv',tab)
 emit(R/'w46_bands.csv',[dict(band=b,**s)for b in ['S','M','L'] for s in stats([r for r in rows if r['band']==b])])
 dic={(r['id'],r['arm']):r for r in rows}
 keys=sorted({r['system']for r in rows});n=len(keys)
 idx=np.array([keys.index(dic[i,'B3']['system']) for i in ids]);rng=np.random.default_rng(151225)
 wi=rng.multinomial(n,np.full(n,1/n),size=10000)[:,idx]
 def arr(k,key):return np.array([float(dic[i,k][key])for i in ids])
 out=[]
 new='M_full';changes=[]
 for k in arms:
  if k==new:continue
  a,b=arr(k,'match'),arr(new,'match')
  delta=(b-a);vals=100*(wi@delta)/wi.sum(axis=1);lo,hi=np.quantile(vals,[.025,.975])
  out.append(dict(vs=k,control=int(a.sum()),new=int(b.sum()),plus=int((delta>0).sum()),minus=int((delta<0).sum()),relative=100*delta.sum()/a.sum(),delta_pp=100*delta.mean(),lo_pp=lo,hi_pp=hi))
  for i,g in zip(ids,delta):
   if g:changes.append(dict(vs=k,id=i,gain=int(g)))
 emit(R/'w46_effects.csv',out)
 if changes:emit(R/'changes.csv',changes)
 top=max(t['control']for t in out)
 best=[v for v in out if v['control']==top];case={t['arm']:t for t in tab}
 a,b=case['B3'],case[new];gates=dict(increase=bool(b['match']>=1.05*top),paired_ci=all(bool(v['lo_pp']>0)for v in best),mechanism=b['match']>case['H']['match'],guard=bool(all(b[k]>=a[k]for k in ['valid','p65','cif']) and b['mean_logerr']<=a['mean_logerr']))
 answer=dict(best=[v['vs'] for v in best],count=top,need=math.ceil(top*1.05),achieved=b['match'],systems=n,gates=gates,decision='RESEARCH_ONLY' if all(gates.values())else 'STOP')
 save(R/'decision.json',answer);print(answer)
if __name__=='__main__':
 cpu()
 for x in sys.argv[1:]:dict(prepare=prepare,predict=predict,evaluate=evaluate,stats=statistics)[x]()
