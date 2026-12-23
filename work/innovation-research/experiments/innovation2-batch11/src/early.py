from pathlib import Path
import json,csv,statistics as st
from collections import defaultdict
P=Path(__file__).resolve().parents[1];A=P/'raw'
def rows(f):return list(csv.DictReader((A/f).open()))
def key(t):return int(t['batch']),int(t['k']),int(t['i'])
base=rows('deficit.csv');arms=rows('changes.csv')
def grp(d):return (int(d['batch']),int(d['tape']),int(d['i']),d['panel'][-1])
def auc(x,field,score):
 a=[t[score] for t in x if t[field]];b=[t[score] for t in x if not t[field]]
 if not a or not b:return 'UNKNOWN'
 return '%.3f'%(sum((u<v)+.5*(u==v) for u in a for v in b)/(len(a)*len(b)))
out=[];pairs=[];md=['# 能否识别缺额，能否确定改动价值','','冻结 9301 的同底座六个提议，按池计算首 12 步中原 Top-p 后仍有至少两个正概率词的位置占比。越低预测越容易缺额。计算 AUROC 时并列给半分。完整序列占比只作长度校正。A 面板已用于初筛。B 面板未用于筛选原型，但此前已看过 B 的实测交付，属于回顾性迁移检查。','',
'|面板|池数|缺额池|满额前段中位数|缺额前段中位数|满额全程中位数|缺额全程中位数|前段识别缺额 AUROC|','|---|---|---|---|---|---|---|---|']
for panel in ['a','b']:
 ext='' if panel=='a' else '_B'
 curves=json.load((A/('support_curves'+ext+'.json')).open());c=defaultdict(list)
 for _,b,s,i,j,legal,active,p0 in curves:c[b,s,i].append(active)
 for t in rows('support_pools'+ext+'.csv'):
  g=key(t)+(panel,);v=c[key(t)];assert len(v)==6
  early=[n for r in v for n in r[:12]]
  assert sum(n>1 for n in early)==int(t['early'])
  u=[q for q in base if grp(q)==g];assert len(u)==1
  q=dict(batch=g[0],tape=g[1],i=g[2],panel=panel,id=t['id'],early=int(t['early'])/len(early),density=int(t['multi'])/int(t['replayed']),under=int(u[0]['base'])<3,positions=int(t['replayed']),mismatch=int(t['mismatch']))
  out.append(q)
  for a in arms:
   if grp(a)==g:pairs.append(dict(**q,arm=a['arm'],delta=int(a['delta']),improve=int(a['delta'])>0))
 sub=[q for q in out if q['panel']==panel]
 def med(f,d):return f"{100*st.median(q[f] for q in sub if q['under']==d):.2f}%"
 md.append('|'+ '|'.join(map(str,[panel.upper(),len(sub),sum(q['under'] for q in sub),med('early',False),med('early',True),med('density',False),med('density',True),auc(sub,'under','early')]))+'|')
assert len(pairs)==len(arms)
md+=['',f"两面板回放 {sum(q['positions'] for q in out):,} 个位置，和原始随机带不一致 {sum(q['mismatch'] for q in out)} 个。",'','## 只在对照确有缺额的池里检验增产','','|面板|方法池对数|实际净增的配对|早期识别增产 AUROC|','|---|---|---|---|']
for panel in ['a','b']:
 sub=[q for q in pairs if q['under'] and q['panel']==panel]
 md.append('|'+ '|'.join(map(str,[panel.upper(),len(sub),sum(q['improve'] for q in sub),auc(sub,'improve','early')]))+'|')
md+=['','此分数使用的是冻结模型的真实生成轨迹。对同一模型可在首 12 步后读取，不是解码前特征。若在另一模型中复制这段计算，其成本并未获准忽略。实际交付及是否缺额仅用作评价。每个方法重复共享对照，两套随机带也共享组成，不能当成相互独立的训练样本或盲测成功。','',
'前段统计的区分能力不能直接转成可部署的生成收益。针对同一组成同一干预能否跨种子稳定增产，参见[重复结果](Repeated_Yield.md)。']
for name,x in [('early_signal.csv',out),('early_signal_pairs.csv',pairs)]:
 with (A/name).open('w') as f:
  w=csv.DictWriter(f,fieldnames=x[0]);w.writeheader();w.writerows(x)
(P/'Early_Signal.md').write_text('\n'.join(md)+'\n')
print('\n'.join(md[6:17]))
