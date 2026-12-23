"""Reconcile two paired repeats by composition. Development statistics only."""
from pathlib import Path
import json,csv,collections,math
B=Path(__file__).resolve().parents[1];E=B.parent
read=lambda p:json.loads(p.read_bytes())
rows=lambda p:list(csv.DictReader(p.open()))
def dump(p,l):
 with p.open('w') as f:
  w=csv.DictWriter(f,fieldnames=l[0]);w.writeheader();w.writerows(l)
def signed(t):return (t>0)-(t<0)
stats=[];cells=[];pools=[]
for k in range(6,12):
 d=E/f'innovation2-batch{k:02d}';r=d/'raw'
 t=read(r/'effects.json')['dev'];proof=read(r/'verified.json')
 candidates=list(t['decisions'])
 q=rows(r/'per_target.csv')
 m={(e['arm'],e['target'],int(e['k'])):e for e in q}
 assert len(m)==len(q)
 keys=sorted(set(z['target'] for z in q))
 assert len(keys)==16
 for n in candidates:
  gains=[];v=proof[n];base=t['totals']['six'];plain=t['totals']['mle']
  for target in keys:
   def ds(a,field):
    return [int(m[n,target,j][field])-int(m[a,target,j][field]) for j in [0,1]]
   gain=ds('six','unique');gm=ds('mle','unique')
   g=min(gain)>0
   gains.append(gain)
   a=dict(batch=k,arm=n,target=target,first=gain[0],second=gain[1],vs_mle_first=gm[0],vs_mle_second=gm[1],positive_any=int(max(gain)>0),positive_both=int(g),net=sum(gain),loss_any=int(min(gain)<0),loss_both=int(max(gain)<0),both_controls=int(g and min(gm)>0),both_capacity=int(max(int(m['six',target,j]['unique']) for j in [0,1])<3))
   for x in ['gap','joint','valid','eform']:
    a[x+'_first'],a[x+'_second']=ds('six',x)
   cells.append(a)
  assert sum(map(sum,gains))==t['totals'][n]['unique']-base['unique']
  z=[sum(g[j] for g in gains) for j in [0,1]]
  rec=t['totals'][n]
  stats.append(dict(batch=k,arm=n,base=base['unique'],mle=plain['unique'],new=rec['unique'],first=z[0],second=z[1],both_seeds=int(min(z)>0),both_seeds_same_formula=sum(min(g)>0 for g in gains),both_seeds_same_formula_possible=sum(j['both_capacity'] for j in cells[-16:]),rate_delta=100*(rec['rate']/base['rate']-1),new_3d=v['six_novel'],lost_3d=v['six_lost'],unknown_3d=v['six_novel_unknown']+v['six_lost_unknown']))
 for target in keys:
  records=[z for z in cells if z['batch']==k and z['target']==target]
  pools.append(dict(batch=k,target=target,arms=len(records),room_both=max(t['both_capacity'] for t in records),positive_any=max(t['positive_any'] for t in records),positive_twice_same_arm=max(t['positive_both'] for t in records)))
dump(B/'raw/repeats.csv',stats);dump(B/'raw/paired_repeats.csv',cells);dump(B/'raw/paired_formulas.csv',pools)
s=lambda data,f:sum(r[f] for r in data)
md=['# 相同方法能否在两套随机带上重复增产','','只看获准晋级的开发候选。以每批的六候选加历史 I11 为同底座。下列数值按同一组成、同一随机带、同一批次内配对。此分析仅用于解释复现性，不增加也不替代验收规则。','',
'|批次|方法|两带各增减|两带均有余量的组成|同组成两带均增|新增 / 流失三维类|吞吐增幅|','|---|---|---|---|---|---|---|']
for t in stats:
 md.append(f"|{t['batch']:02d}|{t['arm']}|{t['first']:+d} / {t['second']:+d}|{t['both_seeds_same_formula_possible']}|{t['both_seeds_same_formula']}|{t['new_3d']} / {t['lost_3d']}|{t['rate_delta']:+.2f}%|")
md+=['',f"{len(stats)} 个晋级候选中，{s(stats,'both_seeds')} 个在两套随机带各自合计均有增产。{len(cells)} 个方法与组成配对中，{s(cells,'positive_any')} 个至少一带增产，{s(cells,'loss_any')} 个至少一带减产。排除任一带对照已交满三份的情况后，两带均有余量的 {s(cells,'both_capacity')} 个方法与组成配对中，{s(cells,'positive_both')} 个在两带均有净增。与 MLE 和同底座同时比较，两带均胜的配对共 {s(cells,'both_controls')} 个。",'',
 f"去除同批不同方法重复计数后，真实开发组成共 {len(pools)} 个。{s(pools,'room_both')} 个在两带都有余量，{s(pools,'positive_twice_same_arm')} 个出现同一方法双带均增。由此能从这些开发记录提取的跨种子稳定获益正例共 {s(pools,'positive_twice_same_arm')} 个。没有把诊断臂、不同方法分别胜出的两带或事后选出的最佳三元组视作正例。",'',
 '这些是对已观测主干干预的描述。单个组成只有两套种子，且多个方法共享对照。不把出现比例当成泛化概率。不能由此判定全体 Transformer 方法无效。','',
 '[逐组成按方法](raw/paired_repeats.csv) · [按组成计数](raw/paired_formulas.csv) · [按算法](raw/repeats.csv)']
(B/'Repeated_Yield.md').write_text('\n'.join(md)+'\n')
print(md[-7]);print(md[-5])
