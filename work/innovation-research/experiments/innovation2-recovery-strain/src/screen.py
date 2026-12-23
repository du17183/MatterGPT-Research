from common import *
def run():
 cpu();check('screen.sha256')
 if not (A/'W45_input.json').exists():pack(45)
 r=[];wide=[];sums=collections.Counter()
 for i,s,t in cases(45):
  x=dls(s);dd=score(s,t,x[0]);dg=snap(x[0])
  scores={float(k):score(s,t,float(k)) for k in GRID}
  for k,v in scores.items():
   r.append(dict(id=i,**v));sums[k]+=v['match']
  hit=[k for k,v in scores.items() if v['match']]
  near=min(hit,key=lambda v:abs(v-1))if hit else None
  a,b=pair(standard(),s,t)
  wide.append(dict(id=i,raw=scores[1.]['match'],p65=a*b,raw_logerr=scores[1.]['logerr'],dls=dd['match'],dls_factor=x[0],dls_status=x[1],dls_grid=scores[dg]['match'],n_success=len(hit),oracle=int(bool(hit)),nearest_success=near,oracle_valid=int(any(v['valid'] and v['match']for v in scores.values()))))
 assert len(wide)==48
 best=min(sums,key=lambda k:(-sums[k],abs(k-1),k))
 for z in wide:z['best_constant']=next(t['match']for t in r if t['id']==z['id']and t['scale']==best)
 res={k:sum(t[k]for t in wide)for k in ['raw','p65','dls','dls_grid','best_constant','oracle','oracle_valid']}
 top=max(res[k]for k in ['raw','dls','dls_grid','best_constant']);need=max(top+2,math.ceil(1.05*top))
 res.update(n=len(wide),trials=len(r),best_fixed=best,top=top,need=need,release=res['oracle']>=need)
 emit(R/'w45_grid.csv',r);emit(R/'w45_rows.csv',wide);emit(R/'w45_constant.csv',[dict(k=k,n=v)for k,v in sums.items()])
 save(R/'screen.json',res);print(res)
if __name__=='__main__':run()
