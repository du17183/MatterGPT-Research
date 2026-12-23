from shared import *
def stumps(X,names):
 masks=[np.zeros(len(X),bool)];rules=[('none',0.)]
 seen={masks[0].tobytes()}
 for j,f in enumerate(names):
  for cut in np.unique(X[:,j])[:-1]:
   mask=X[:,j]<=cut
   if mask.tobytes() not in seen:
    masks.append(mask);rules.append((f,float(cut)));seen.add(mask.tobytes())
 return np.asarray(masks,float),rules
def exact(X,d,names):
 # Only sign-changing rows matter to the objective. Every split on them can be extended to the full data.
 sub=d!=0;masks,rules=stumps(X[sub],names);y=d[sub]
 s=masks@y
 def pred(k):return (np.zeros(len(X),bool) if k==0 else X[:,names.index(rules[k][0])]<=rules[k][1])
 def which(k,inv):
  f,t=rules[k]
  return ('U' if inv else 'C') if k==0 else f+(' > ' if inv else ' <= ')+str(t)
 def child(S,t):
  gap=S-t*.5;idx=abs(gap).argmax(1);v=S[np.arange(len(idx)),idx]
  return np.maximum(v,t[:,0]-v),idx,v<t[:,0]*.5
 # all singles and best children by block
 one=np.maximum(s,y.sum()-s);ii=int(one.argmax());fl=bool(s[ii]<y.sum()/2)
 opt=-1;best=None
 for start in range(0,len(s),128):
  stop=min(len(s),start+128);x=s[start:stop,None]
  a=(masks[start:stop]*y)@masks.T
  ls,li,linv=child(a,x);rs,ri,rinv=child(s[None,:]-a,y.sum()-x)
  pos=int((ls+rs).argmax());mx=ls[pos]+rs[pos]
  if mx>opt:
   opt=mx;best=(start+pos,li[pos],linv[pos],ri[pos],rinv[pos])
 root,l,il,r,ir=best
 single=pred(ii)^fl;two=np.where(pred(root),pred(l)^il,pred(r)^ir)
 assert int(d@two)==int(opt)>=int(one[ii])==int(d@single)
 return [(single,which(ii,fl)),(two,'if '+which(root,False)+' then '+which(l,il)+' else '+which(r,ir))],len(s)
def verify():
 rng=np.random.default_rng(6017)
 for it in range(60):
  x=rng.integers(0,4,(11,3));d=rng.integers(-1,2,11);nm=['a','b','c']
  res,_=exact(x,d,nm);m,_=stumps(x,nm);a=np.vstack([m,1-m])
  v=max(max(a@(d*w))+max(a@(d*(1-w)))for w in m)
  assert v==int(res[1][0]@d)
 print('60 small integer instances exhaustive proof check PASS')
if __name__=='__main__':
 verify()
 var=read(OUT/'X.csv');features=list(var[0])[4:]
 raw={(r['target'],r['bank']):r for r in var if r['panel']=='JV'}
 z=read(OUT/'jv_outcomes.csv');fout=[];info=[]
 for bank in banks():
  ys=[r for r in z if r['bank']==bank];d=np.array([int(v['delta'])for v in ys])
  c=sum(int(v['B3ref']) for v in ys);ref=max(sum(int(v[m]) for v in ys) for m in ['B1','B2','B3ref','U'])
  for group in ('Q','QD','QDP'):
   fs=[s for s in features if s[0] in group]
   x=np.array([[float(raw[v['target'],bank][s])for s in fs]for v in ys]);res,n=exact(x,d,fs)
   for depth,(route,rule)in enumerate(res,1):
    mx=int(c+d@route)
    rec=dict(bank=bank,family=group,depth=depth,splits=n,train_max=mx,best=ref,need=need(ref),won=int((route&(d>0)).sum()),lost=int((route&(d<0)).sum()),delta_pct=100*(mx-ref)/ref,rule=rule)
    fout.append(rec)
    if bank=='First':print(rec)
   if group=='QDP' and bank=='First':
    for j,s in enumerate(fs):
     cols=x[:,j];vals=cols[d!=0];u=cols[d>0];v=cols[d<0]
     seps=sorted(set(vals));r=max((int(d@(cols<=t)),t) for t in seps);l=max((int(d@(cols>t)),t) for t in seps)
     info.append(dict(name=s,gain_median=np.median(u),loss_median=np.median(v),best_net=max(r[0],l[0]),best_op='<='if r[0]>l[0] else '>',cut=r[1]if r[0]>l[0]else l[1]))
 emit(OUT/'oracle_rules.csv',fout);emit(OUT/'marginal_features.csv',sorted(info,key=lambda r:-r['best_net']))
