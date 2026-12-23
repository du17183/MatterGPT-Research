from shared import *
from sklearn.metrics import roc_auc_score,average_precision_score
def ceiling(scores,y):
 # Retrospective best possible cutoff, preserving ties; gain of never switching is zero
 idx=np.argsort(-scores);v=scores[idx];last=np.r_[v[1:]!=v[:-1],True]
 return max(0,int(np.cumsum(y[idx])[last].max()))
def main():
 by=defaultdict(dict)
 for z in read(OUT/'held_predictions.csv'):
  m=z['mode'],z['family'],z['model'];key0=(z['target'],z['bank'])
  assert key0 not in by[m];by[m][key0]=float(z['score'])
 rows=read(OUT/'jv_outcomes.csv')
 ids=[r['target']for r in rows if r['bank']=='First'];bn=list(banks())[:-1]
 keys=[(t,b)for b in bn for t in ids];lookup={(r['target'],r['bank']):r for r in rows}
 assert len(keys)==len(set(keys))==4608
 b1,b2,c,u,y=[np.array([int(lookup[k][f]) for k in keys]).reshape(9,512)for f in ['B1','B2','B3ref','U','delta']]
 assert np.array_equal(u-c,y)
 refs={'B1':b1,'B2':b2,'C':c,'U':u}
 boot=np.random.default_rng(PLAN['seed']).multinomial(512,np.full(512,1/512),size=PLAN['draws']).astype(float)
 pop=[];rb=[];ci=[];per=[];truth={r['target']:r for r in read(OUT/'cases61.csv')}
 metrics=[]
 for m,xx in by.items():
  assert set(xx)==set(keys)
  mode,fam,model=m;ms=dict(mode=mode,family=fam,method=model)
  x=np.array([xx[k]for k in keys]).reshape(9,512);choose=x>.5;real=c+choose*y
  w=(choose&(y>0)).sum(1);l=(choose&(y<0)).sum(1)
  for j,b in enumerate(bn):
   paired=(real[j]-c[j]);max_ref=max(int(arr[j].sum())for arr in refs.values())
   r=dict(**ms,bank=b,chosen=int(choose[j].sum()),gained=int(w[j]),lost=int(l[j]),total=int(real[j].sum()),vs_C=int(paired.sum()),vs_best=int(real[j].sum())-max_ref)
   rb.append(r)
   if not j:
    sel=y[j]!=0
    auc=roc_auc_score(y[j,sel]>0,x[j,sel]);ap=average_precision_score(y[j,sel]>0,x[j,sel])
    low,high=np.quantile(100*(boot@paired)/512,[.025,.975])
    pop.append(dict(**r,relative_pct=100*paired.sum()/c[j].sum(),pp=100*paired.mean(),lo_pp=low,hi_pp=high,AUC_61=auc,AP_61=ap,
           oracle_score_ceiling=int(c[j].sum()+ceiling(x[j],y[j])),random8_mean=real[1:].sum(1).mean(),random8_vs_C=(real[1:]-c[1:]).sum(1).mean(),
           random8_positive=int(((real[1:]-c[1:]).sum(1)>0).sum())))
    if fam=='QDP':
     for i,t in enumerate(ids):
      if t in truth:truth[t][mode+'_'+model]=round(x[j,i],6)
  for k,sl in [('First',slice(0,1)),('Random8',slice(1,9))]:
   for ref,q in refs.items():
    diff=(real[sl]-q[sl]).mean(0);ci.append(dict(**ms,subset=k,baseline=ref,base_hit=q[sl].sum(1).mean(),new_hit=real[sl].sum(1).mean(),delta_pp=100*diff.mean(),relative=100*diff.sum()/q[sl].sum(1).mean()))
    metrics.append(diff)
 ivals=np.quantile(100*(boot@np.array(metrics).T)/512,[.025,.975],axis=0)
 for i,v in enumerate(ci):v.update(lo_pp=ivals[0,i],hi_pp=ivals[1,i])
 emit(OUT/'held_summary.csv',pop);emit(OUT/'held_by_bank.csv',rb);emit(OUT/'held_CI.csv',ci);emit(OUT/'cases_scored.csv',list(truth.values()))
 a=read(OUT/'ceilings.csv')[0];limit=int(a['required']);mx=int(a['oracle'])
 rules=read(OUT/'oracle_rules.csv');dc=max(int(z['train_max'])for z in rules if z['bank']=='First')
 top=max(row['total']for row in pop);ce=max(r['oracle_score_ceiling'] for r in pop)
 decision=dict(reference=int(a['strong']),required=limit,oracle=mx,tree2=dc,held_max=top,score_oracle_max=ce,open_independent=bool(mx>=limit and max(top,dc)>=limit))
 save(OUT/'gate.json',decision);print(decision)
 for v in pop:
  print(v['mode'],v['family'],v['method'],*[round(v[k],3) for k in ['chosen','gained','lost','total','lo_pp','hi_pp','AUC_61','oracle_score_ceiling','random8_vs_C']])
if __name__=='__main__':main()
