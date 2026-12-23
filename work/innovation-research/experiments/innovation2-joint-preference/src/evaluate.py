from base import *
from sklearn.metrics import average_precision_score,roc_auc_score
P=read(C/'plan.json')
pre=read(A/'pre.json')[:64];rt=read(A/'route.json')[:64];gold=read(A/'outcomes.json')
assert len(set(x['el']for x in pre))==64
z=dict(np.load(R/'predictions.npz'))
B=rows(A/'baseline.csv');a=rows(A/'actions.csv')
choice=defaultdict(list)
for x in rows(R/'choices.csv'):choice[x['method']].append(x)
for l in choice.values():assert [r['target']for r in l]==[d['target']for d in pre]
mask=np.array([r['allowed']=='True'for r in a]).reshape(64,9)
WINS=np.array([r['kind']=='win'for r in a]).reshape(64,9)
DANGER=np.array([r['kind']=='loss'for r in a]).reshape(64,9)
V=np.array([[float(r[k])for k in metric+['diff_s']]for r in a]).reshape(64,9,7)
start=np.array([[float(r[k])for k in metric+['s']]for r in B])
assert np.array_equal(WINS,V[:,:,5]>0)and np.all(~WINS|mask)and np.all(DANGER==(V[:,:,:6]<0).any(2))
eligible=np.arange(64)
def pick(k,forced=False):
 return np.array([int(row['forced'if forced else 'decision'])for row in choice[k]])
def changes(indices):
 assert np.all((indices<0)|mask[eligible,indices])
 return V[eligible,indices,:]*(indices>=0)[:,None]
def ci(l):return np.round(np.quantile(l,[.025,.975]),6).tolist()
def stats():
 rng=np.random.default_rng(P['resample_seed'])
 num=rng.multinomial(64,np.ones(64)/64,P['bootstrap']).astype(float)
 w=mask/np.maximum(mask.sum(1,keepdims=True),1)
 uni=(w[:,:,None]*V).sum(1)
 total=start.sum(0)
 groups={k:changes(pick(k))for k in z}
 groups.update(A5=np.zeros_like(start),uniform=uni)
 controls=['A5','jointPoint','factor','setValue','catalog','nextDiversity','uniform']
 table=[];details=[];ranking=[];confidence={};byblock=[];ledger=[]
 def r(x):return round(float(x),6)
 for k,x in groups.items():
  hist=(num@x);joint=x[:,5]
  counts={};acts=pick(k)if k in z else np.full(64,-1)
  flags=acts>=0
  counts.update(swaps=int(flags.sum()),wins=int((joint>0).sum()),lost_joint=int(-(joint[joint<0]).sum()),harm=int((x[:,:6]<0).any(1).sum()),flat=int(np.sum(flags&(x[:,:6]==0).all(1))))
  if k=='uniform':
   counts=dict(swaps=int(mask.any(1).sum()),wins=r((w*WINS).sum()),lost_joint=r((w*np.maximum(-V[:,:,5],0)).sum()),harm=r((w*DANGER).sum()),flat=r((w*(~(WINS|DANGER))).sum()))
  final=total+x.sum(0)
  table.append(dict(method=k,**counts,net=r(joint.sum()),gain_pct=r(100*joint.sum()/104),**{n:r(v)for n,v in zip(metric,final)},ds=r(x[:,6].sum()),service_s=r(final[6]),ci_low=ci(hist[:,5])[0],ci_high=ci(hist[:,5])[1]))
  if k=='uniform':continue
  confidence[k]={'difference_vs':{n:dict(net=r((joint-groups[n][:,5]).sum()),ci=ci(num@(joint-groups[n][:,5])))for n in controls},
      'change':{n:ci(hist[:,i]) for i,n in enumerate(metric+['seconds'])},'vs_reselected_best':ci(hist[:,5]-np.max(np.column_stack([num@groups[n][:,5]for n in controls]),axis=1))}
  if '@'in k:continue
  for b in 'abcdefgh':
   q=np.array([v['block']==b for v in pre])
   byblock.append(dict(method=k,block=b,targets=int(q.sum()),swaps=int(flags[q].sum()),win=int((joint[q]>0).sum()),harm=int((x[q,:6]<0).any(1).sum()),base=int(sum(start[q,5])),final=int(sum(start[q,5]+joint[q])),net=int(joint[q].sum()),diff_s=r(x[q,6].sum())))
  for i,v in enumerate(pre):
   sel=acts[i];t=v['name'];n=rt[i]['a5'];m=rt[i]['swaps'][sel]['subset']if sel>=0 else n
   assert all(np.array(gold[t]['comb'][m]['y'])==start[i,:6]+x[i,:6])
   details.append(dict(method=k,target=v['target'],block=v['block'],seed=v['seed'],a5=n,chosen=m,action=sel,kind=classify(x[i])if sel>=0 else 'keep',base=int(start[i,5]),final=int(start[i,5]+joint[i]),**dict(zip(metric+['s'],x[i]))))
  if k not in z:continue
  def hit(j):return WINS[eligible,j]&(j>=0)
  forced=pick(k,True);top=changes(forced);ok=hit(forced)
  for pop,use in [('all',np.ones_like(mask)),('routable',mask)]:
   tag=WINS[use];p=z[k][use];harm=DANGER[use];good=p>1e-12
   ranking.append(dict(method=k,subset=pop,actions=len(p),opportunities=int(tag.sum()),prevalence=r(tag.mean()),flagged=int(good.sum()),correct=int((good&tag).sum()),false_flags=int((good&~tag).sum()),flagged_harm=int((good&harm).sum()),flagged_lost_joint=int((good&(V[:,:,5][use]<0)).sum()),flagged_flat=int((good&~tag&~harm).sum()),precision=r((good&tag).sum()/max(1,good.sum())),recall=r((good&tag).sum()/tag.sum()),AP=r(average_precision_score(tag,p)),AUC=r(roc_auc_score(tag,p)),top1_safe_pools=int(ok.sum())if pop=='routable'else '',forced_net=int(top[:,5].sum())if pop=='routable'else ''))
  for i,act in enumerate(z[k]):
   order=sorted(np.flatnonzero(mask[i]),key=lambda j:(-act[j],rt[i]['swaps'][j]['subset']))
   for j in range(9):
    ledger.append(dict(method=k,target=pre[i]['target'],action=j,rank=order.index(j)+1 if j in order else 0,score=act[j],chosen=int(acts[i]==j),truth=a[i*9+j]['kind']))
 put(R/'comparison.csv',table);put(R/'ranking.csv',ranking);put(R/'by_block.csv',byblock);put(R/'by_target.csv',details);put(R/'action_scores.csv',ledger);save(R/'uncertainty.json',confidence)
 roster=[]
 lm={(x['method'],x['target'],x['action']):x for x in ledger}
 for r0 in a:
  t=r0['target'];j=int(r0['action'])
  v={k+'_'+n:lm[k,t,j][n]for k in ('jointSwap','catalog','jointPoint')for n in ('score','rank','chosen')}
  roster.append({**r0,**v})
 put(R/'all_576.csv',roster)
 put(R/'positive_26.csv',[x for x in roster if x['kind']=='win'])
 put(R/'wrong_switches.csv',[x for x in roster if x['kind']=='loss'and(x['jointSwap_chosen']or x['catalog_chosen']or x['jointPoint_chosen'])])
 # Diagnostic upper bound with a perfect gate allowed only to accept/reject a frozen first choice.
 tests={}
 for k in ['jointSwap','catalog','jointPoint','setValue','noContext','pilotOnly']:
  f=pick(k,True);x=changes(f);ok=(x[:,5]>0)
  runs=[v for v in table if v['method'].startswith(k+'@')]
  g=groups[k];tests[k]=dict(oracle_abstain=int(total[5]+ok.sum()),oracle_under_cap=int(total[5]+np.sum(ok&(x[:,6]<=1e-10))),wins=[pre[i]['target']for i in np.where(ok)[0]],seed_net=[v['net']for v in runs],passes=dict(count=bool(g[:,5].sum()>=6),guards=bool(np.all(g[:,:5].sum(0)>=0)),time=bool(g[:,6].sum()<=1e-10),strong=bool(all(g[:,5].sum()>groups[m][:,5].sum() for m in controls if m!=k)),seeds=sum(v['net']>0 for v in runs)>=2))
 tests['admit']=all(tests['jointSwap']['passes'].values())
 save(R/'gates.json',tests)
 print('admit',tests['admit'])
if __name__=='__main__':stats()
