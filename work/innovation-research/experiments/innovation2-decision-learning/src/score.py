from commit import *
from scipy.stats import binomtest
import search
def ci(a):
 q0,q1=np.percentile(a,[2.5,97.5])
 return [float(round(q0,5)),float(round(q1,5))]
def score(split):
 assert load(R/'ceiling.json')['release']
 panel=read(A/(split+'.csv'));D=dict(np.load(A/(split+'_matrix.npz')))
 table=read(R/f'{split}_commitments.csv');Y=labels(split).reshape(-1,6,6)
 n=len(Y);y=labels(split)
 params={r['id']:y[i]for i,r in enumerate(panel)}
 base,obs,T,idx=packy(split,D)
 upper=totals(obs).max(-1)
 anymax=totals(np.minimum(3,T.sum(-1))).max(-1)
 method=list(dict.fromkeys(r['method']for r in table))
 moves={k:np.full((n,6),-1,int)for k in method};values={k:np.full((n,6),-1,int)for k in method};gaps=[];audit=[];details=[]
 for r in table:
  k=r['method'];b,i,j=[int(r[a])for a in ['block','pool','request']]
  assert moves[k][b,i]==values[k][b,j]==-1
  u=[int(v)for v in r['items'].split()];ids=r['ids'].split()
  assert ids==[panel[(6*b+i)*6+t]['id']for t in u] and len(set(u))==3 and float(r['target'])==centers[j]
  if not k.startswith('own_')or k=='own_blend':assert np.array_equal(u,idx[b,i,j])
  hits=np.array([int(abs(params[v]-centers[j])<=.50)for v in ids])
  assert (T[b,i,j,u]==hits).all()
  values[k][b,j]=hits.sum();moves[k][b,i]=j
  if k in ['cycle','own_blend','full','random409','list','spo','mse']:
   for v,h in zip(ids,hits):details.append(dict(method=k,block=b,pool=i,target=centers[j],id=v,response=params[v],hit=h))
 for k in method:
  assert np.all(np.sort(moves[k],axis=1)==ix) and values[k].min()>=0
  if not k.startswith('own_'):assert np.all(values[k].sum(1)<=upper)
  assert np.all(values[k].sum(1)<=anymax)
 a=values['cycle'];h=a.sum(1);emp=(a>0).sum(1)
 competitors=[k for k in method if k!='cycle'and not any(k.endswith('_'+str(s))for s in plan['seeds'])]
 best=max(competitors,key=lambda k:values[k].sum())
 W=np.random.default_rng(spec['bootstrap_seed']).multinomial(n,[1/n]*n,size=plan['bootstrap'])
 rounded=[]
 for k,z in values.items():
  head=z.sum(1);d=h-head;opp=a-z;P=int((d>0).sum());M=int((d<0).sum())
  rec=dict(method=k,total=int(head.sum()),rate=round(float(z.sum()/(18*n)),6),served=int((z>0).sum()),delta=int(d.sum()),
   gain=int(opp[opp>0].sum()),loss=int(-opp[opp<0].sum()),paired_interval=ci(W@d),rate_diff_pp=ci(100*(W@d)/(18*n)),win=P,draw=n-P-M,loss_blocks=M,sign_p=round(float(binomtest(P,M+P).pvalue),6) if P+M else 1.,assignment_differences=int((moves[k]!=moves['cycle']).sum()),**{f'hits_{t}':int(z[:,j].sum())for j,t in enumerate(centers)})
  rounded.append(rec)
 emit(R/f'{split}_scores.csv',rounded);emit(R/f'{split}_queries.csv',details)
 emit(R/f'{split}_blocks.csv',[dict(block=b,conditional_upper=int(upper[b]),full_upper=int(anymax[b]),**{k:int(z[b].sum())for k,z in values.items()})for b in range(n)])
 # A separately marked historical feedback control (cannot be scored with a single static commitment).
 mat=np.stack([D[t]for t in ('RF','ET','HGB')],axis=1)
 trace=[a for i,x in enumerate(mat)for a in search.run(x,search.Desk(Y[i]),'ordinal',i)]
 emit(R/f'{split}_adaptive.csv',trace)
 dyn=int(sum(a['hits']for a in trace))
 control={k:int(values[k].sum())for k in competitors};reselect=ci(W@h-np.stack([W@values[k].sum(1)for k in competitors]).max(0))
 bp=next(v for v in rounded if v['method']==best)
 seedresults=[{k:int(values[k+'_'+str(s)].sum())for k in spec['ablations']}|{'seed':s}for s in plan['seeds']]
 num=int(h.sum());required=math.ceil(1.05*control[best])
 rules=dict(gain=num>=required,CI=bp['paired_interval'][0]>0 and reselect[0]>0,population=bp['served']<=int(emp.sum()),
            three_seeds=all(z['cycle']>max(z['full'],control['own_blend'])for z in seedresults),mechanism=num>max(control['full'],control['random409'],control['swap']))
 sub=dict(split=split,blocks=n,queries=18*n,proposed=num,served=int(emp.sum()),strongest=bp,all_controls=control,require=required,rel_pct=round(100*(num/control[best]-1),5),best_reselected_ci=reselect,seeds=seedresults,adaptive_supplement=dyn,upper_fixed=int(upper.sum()),upper_any=int(anymax.sum()),gate=rules,decision='GO'if all(rules.values())else'STOP')
 save(R/f'{split}_decision.json',sub)
 print(split,n,'cycle',num,'best',best,control[best],'relative',sub['rel_pct'],'dyn',dyn,'criteria',rules,flush=True)
if __name__=='__main__':
 check('sealed.sha256')
 for s in sys.argv[1:]:score(s)
