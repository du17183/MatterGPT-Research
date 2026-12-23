"""Counterfactual-free replay of frozen 9301 on the recorded dev-A proposals. No generation or reconstruction."""
from backbone import *
from assess import names
from architecture_pilots import SYSTEMS
import numpy as np,csv,hashlib,statistics as st
from collections import Counter,defaultdict
A=B/'raw'
def rows(p):return list(csv.DictReader(p.open()))
def dump(p,l):
 with p.open('w') as f:
  w=csv.DictWriter(f,fieldnames=l[0]);w.writeheader();w.writerows(l)
def cohort(p,r):
 p=p['proposals'];w=[q['slices'].split() for q in p]
 v=torch.full((6,max(map(len,w))+1),V['<'],dtype=torch.long)
 v[:,0]=V['>']
 for j,t in enumerate(w):v[j,1:len(t)+1]=torch.tensor([V[tk] for tk in t])
 prop=torch.tensor([[r['property']]]*6,dtype=torch.float)
 sym=F.one_hot(torch.tensor([SYSTEMS.index(r['phase'])]*6),7).float()
 return p,w,v,prop,sym
@torch.inference_mode()
def main():
 torch.set_num_threads(4)
 m,h,g,M,P,_,draw,hashes=model('cpu')
 assert hashes==read(A/'features.json')['hashes']
 mask=M(g)
 data=defaultdict(list)
 for r in rows(A/'observed_pools.csv'):data[int(r['batch']),int(r['k']),int(r['i'])].append(r)
 stats=[];details=[];curve=[]
 for (k,t,i),rec in data.items():
  assert len(rec)==20
  d=E/f'innovation2-batch{k:02d}'
  r=read(d/'config/roster-dev-a.json')[i]
  ledger=read(d/'raw'/('screen' if not t else 'screen2')/'six/proposal-ledger'/f'{i:03d}.json')
  p,words,x,prop,sym=cohort(ledger,r)
  tape=np.random.default_rng(p[0]['sampling_seed']).random((6,416))
  assert x.size(1)<=416
  logits=m(x,prop=prop,sym=sym)[0];h.clear()
  vals=[]
  for j,w in enumerate(words):
   assert hashlib.sha256(tape[j].astype('<f8').tobytes()).hexdigest()==p[j]['tape_sha']
   first=next(q for q,u in enumerate(w) if u.isdecimal())+1
   state=P(g);end=len(w)+int(p[j]['status']=='EOS')
   allowed=torch.zeros(end-first,len(V),dtype=torch.bool)
   observed=[]
   for u in range(end):
    if u>=first:
     obs=V[w[u]] if u<len(w) else V['<']
     support=sorted(mask.allowed_ids(state,415-u))
     assert obs in support,(k,t,i,j,u,obs)
     allowed[u-first,support]=True;observed.append(obs)
    if u<len(w):state.append(w[u])
   if not observed:continue
   q=(logits[j,first:end]/.9).masked_fill(~allowed,-torch.inf)
   a,z=q.sort(-1,descending=True);tail=a.softmax(-1).cumsum(-1)>.9
   flags=F.pad(tail[:,:-1],(1,0),value=False)
   assert allowed.sum(-1).max()<=50
   after=q.masked_fill(flags.scatter(1,z,flags),-torch.inf).softmax(-1)
   draws=draw(after,torch.tensor(tape[j,first:end].copy(),dtype=torch.float64))
   dif=(draws.reshape(-1)!=torch.tensor(observed));n=(after>0).sum(-1);b=allowed.sum(-1)
   row=dict(batch=k,k=t,i=i,id=r['structure_group'],slot=j,status=p[j]['status'],positions=len(observed),mismatch=int(dif.sum()),legal_multi=int((b>1).sum()),active_multi=int((n>1).sum()),early_multi=int((n[:12]>1).sum()),min_peak=float(q.softmax(-1).amax(-1).min()))
   vals.append(row);details.append(row)
   curve.append([row['id'],k,t,i,j,b.tolist(),n.tolist(),q.softmax(-1).amax(-1).tolist()])
  assert len(vals)==6
  sm=lambda f:sum(x[f] for x in vals)
  stats.append(dict(batch=k,k=t,i=i,id=r['structure_group'],base=int(rec[0]['base']),shortfall=3-int(rec[0]['base']),graphs=rec[0]['screen_base'],any_change=any(x['inputs_equal']=='False' for x in rec),any_key_change=any(int(x['set_change']) for x in rec),graph_edits=sum(int(x['set_change']) for x in rec),replayed=sm('positions'),mismatch=sm('mismatch'),legal_multi=sm('legal_multi'),multi=sm('active_multi'),early=sm('early_multi'),frozen=sm('active_multi')==0,terminal=all(x['status']=='EOS' for x in vals)))
 dump(A/'support_all_draws.csv',details);dump(A/'support_pools.csv',stats)
 save(A/'support_curves.json',curve)
 groups=[('满额',[s for s in stats if s['base']==3]),('未满额',[s for s in stats if s['base']<3])]
 md=['# 冻结生成支持与干预位置','','取六批 dev-A 的同底座配对带，在 CPU 上用原 checkpoint、原语法状态、相同采样带做逐位置教师强制回放。不构造另一条候选，不使用 B3，未改变任何决策。逐槽检查随机带散列。只将完整到 EOS 且重放词完全一致的池用于路径固定判断。','',
 '|分层|池数|缺额|任一方法改入槽输入|任一方法改图集|图集变化次数|全池无可分叉步|每条分叉位置中位数|','|---|---|---|---|---|---|---|---|']
 for label,ls in groups:
  sm=lambda f:sum(q[f] for q in ls)
  cells=[label,len(ls),sm('shortfall'),sm('any_change'),sm('any_key_change'),str(sm('graph_edits'))+'/'+str(len(ls)*20),sum(q['frozen'] and q['terminal'] and q['mismatch']==0 for q in ls),st.median(q['active_multi'] for q in details if (q['batch'],q['k'],q['i']) in {(s['batch'],s['k'],s['i']) for s in ls})]
  md.append('|'+'|'.join(map(str,cells))+'|')
 frozen=[q for q in stats if q['frozen'] and not q['mismatch'] and q['terminal']]
 total=lambda f:sum(q[f] for q in stats)
 md+=['',f"回放 {len(details)} 条、{total('replayed')} 个位置，实际词差异 {total('mismatch')}。C2 允许多选 {total('legal_multi')} 个位置，原 Top-p 后仍有正概率多选 {total('multi')} 个。无可分叉步的可核对池共 {len(frozen)} 个，缺额 {sum(q['shortfall'] for q in frozen)}/{total('shortfall')}。",'',
 '这里的固定只针对冻结概率和原支持集。修改模型后支持可能变化。满额标签来自回放后的 D4，不可提前用于选择，不估算在线收益。筛查各方法均在各自批次与相同组成、相同随机带配对，不把不同批次的净增量汇成一个算法。','',
 '[逐提议](raw/support_all_draws.csv) · [逐池](raw/support_pools.csv) · [按目标、批次、带、组成号、候选号、合法宽度、截断后宽度、截断前峰值保存的曲线](raw/support_curves.json)']
 (B/'Support_Audit.md').write_text('\n'.join(md)+'\n')
 print('\n'.join(md[6:10]))
if __name__=='__main__':main()
