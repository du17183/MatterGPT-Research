from model import *
def actions(split):
 raw=dict(np.load(A/(split+'_matrix.npz')));data=dict(np.load(R/(split+'_blind.npz')))
 b,F,W,_=eval_panel(split)
 plans=[];sig={}
 for k,v in raw.items():
  prob=scorematrix(v);select,score=top3(prob)
  plans.append(('own_'+k,score,select))
  if k!='blend':plans.append(('fixed_'+k,np.take_along_axis(prob,W,axis=-1).sum(-1),W))
 for k,v in data.items():
  assert np.max(abs(v-b))<=rho+1.e-10
  plans.append((k,v,W))
 return plans
def commit(split):
 rows=read(A/(split+'.csv'));acts=[];stats0=[]
 for k,score,T in actions(split):
  p=correct(score);allvalues=totals(score)
  for n,m in enumerate(p):
   near=abs(allvalues[n]-allvalues[n].max())<1.e-10
   assert (m==perms[near]).all(axis=-1).any()
   stats0.append(dict(method=k,block=n,near=int(near.sum()),optimum=float(allvalues[n].max())))
   for i,j in enumerate(m):
    idx=T[n,i,j];assert len(set(idx))==3
    q=[rows[(6*n+i)*6+t]['id'] for t in idx]
    acts.append(dict(method=k,block=n,pool=i,request=int(j),target=float(centers[j]),items=' '.join(map(str,idx)),ids=' '.join(q)))
 emit(R/f'{split}_commitments.csv',acts);emit(R/f'{split}_ties.csv',stats0)
 print(split,'actions',len(acts),'static arms',len(set(r['method']for r in acts)))
def blind():
 assert not (A/'test_labels.csv').exists()
 for t in ['dev','confirm','test']:commit(t)
def unlock():
 check('screen.sha256');check('design.sha256');check('sealed.sha256')
 assert not (A/'test_labels.csv').exists()and load(R/'ceiling.json')['release']
 assert not (E/'innovation2-window-search/raw/test_labels.csv').exists()
 ids=read(A/'test.csv')
 assert len(ids)==len({v['system'] for v in ids})==936
 keys={v['id']:v for v in ids};labels=[]
 for r in source():
  if r['jid']in keys:
   t=keys[r['jid']];assert paired(r)and t['formula']==str(key(r['atoms']['elements'])) and r['optb88vdw_bandgap']==float(t['opt'])
   labels.append(dict(id=r['jid'],mbj=r['mbj_bandgap']))
 assert len(labels)==len(set(d['id']for d in labels))==936
 emit(A/'test_labels.csv',labels);print('Read',len(labels),'new responses after static commitments')
if __name__=='__main__':
 {'blind':blind,'release':unlock}[sys.argv[1]]()
