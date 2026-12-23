"""Exploratory checks only. Keep repetitions together. No reselection of algorithms."""
from report48 import *
import itertools
def signs(observed):
 v=list(observed);bound=abs(sum(v))-1.e-10
 hits=sum(abs(sum(q*d for q,d in zip(v,flip)))>=bound for flip in itertools.product((-1,1),repeat=len(v)))
 return [hits,2**len(v),hits/(2**len(v))]
def early():
 old=rows('history_scores.csv')
 methods={
  'D vs S':lambda w:w['six']-w['d'],
  'P vs S':lambda w:w['six']-w['p'],
  'DP vs S':lambda w:w['six']-w['dp'],
  'DP minus D':lambda w:w['d']-w['dp'],
  'DP interaction':lambda w:w['DP_interaction_s'],
  'C vs DP':lambda w:w['dp']-w['auto'],
  'C vs ordinary':lambda w:w['ordinary']-w['auto']}
 out=[]
 for n,f in methods.items():
  values=collections.defaultdict(list)
  for row in old:
   v={k:float(t) for k,t in row.items() if k not in ['block','fixed_guard']}
   values[row['block'][-1]].append(f(v))
  by=[st.mean(values[c]) for c in 'abcdef']
  assert len(by)==6 and all(len(g)==2 for g in values.values())
  sims=signs(by)
  out.append(dict(contrast=n,**dict(zip('abcdef',by)),avg_s=st.mean(by),positive=sum(t>0 for t in by),drop_min=min((sum(by)-v)/5 for v in by),drop_max=max((sum(by)-v)/5 for v in by),sign_fraction=sims[-1]))
 write('old_cluster_sensitivity.csv',out)
 return out
def main():
 out=early();b=read(A/'blocks.json')
 if len(b)<18:
  print([(t['contrast'],t['positive'],round(t['avg_s'],4),t['sign_fraction']) for t in out]);return
 r=[];ps=[]
 for n in list(name)[:-1]:
  slices=collections.defaultdict(list)
  for k,z in b.items():
   u=z['auto'];v=z[n];gain=(u['rate']/v['rate']-1)*100
   slices['earlier' if u['position']<v['position'] else 'later'].append(gain)
  for s,g in slices.items():
   r.append(dict(baseline=n,auto_order=s,n=len(g),wins=sum(v>0 for v in g),median_gain=st.median(g)))
  val=[st.mean(z[n]['seconds']-z['auto']['seconds'] for k,z in b.items() if k[0]==c) for c in 'abc']
  if n!='fixed':ps.append(dict(baseline=n,A=val[0],B=val[1],C=val[2],sign_fraction=signs(val)[-1]))
 write('new_cluster_sensitivity.csv',ps);write('ordering.csv',r)
 t=['''# 附录　研究结论的敏感性

这是事后描述性复核，未参与门槛设定或算法选择。上一轮将同一个组成块的两轮种子先平均，本轮将同一面板的六个负载先平均。正秒数代表比较方案节时，交互项单独表示超出相加预期的节时。不能把一次冷启动拆成大量槽级独立样本。

## 历史消融的六个独立块

|效应|平均秒|正效应块|逐一去掉一块后的均值范围秒|双侧翻转比例|
|---|---:|---:|---:|---:|''']
 names=['仅 D 对原六','仅 P 对原六','DP 对原六','在 D 上加入 P','D 与 P 的交互','在 DP 上加入 C','自动对普通延迟，均含 DP']
 for label,v in zip(names,out):
  t.append(f"|{label}|{v['avg_s']:+.3f}|{v['positive']}/6|{v['drop_min']:+.3f} 至 {v['drop_max']:+.3f}|{v['sign_fraction']:.4f}|")
 t+=['''
## W48 面板内平均节时

|同预算基线|A 秒|B 秒|C 秒|双侧翻转比例|
|---|---:|---:|---:|---:|''']
 for v in ps:
  t.append(f"|{name[v['baseline']]}|{v['A']:+.3f}|{v['B']:+.3f}|{v['C']:+.3f}|{v['sign_fraction']:.4f}|")
 t+=['''
双侧翻转比例把每个独立块的配对差整体乘以 +1 或 −1，枚举所有组合，将有符号差相加后取绝对值，得到 |∑ᵢ Δᵢ|，统计不小于原观测量的组合比例。该诊断只有在独立、符号可交换时才有检验意义。上轮有 64 种组合，本轮只有 8 种，所以即使三块同方向，双侧比例也至少为 0.25。多项对照未作显著性宣称，原报告的描述性重抽样区间仍保留。

## 冷启动顺序检查

|基线|I11 顺序|块数|I11 较快|增幅中位数|
|---|---|---:|---:|---:|''']
 for v in r:
  t.append(f"|{name[v['baseline']]}|{'在前' if v['auto_order']=='earlier' else '在后'}|{v['n']}|{v['wins']}|{v['median_gain']:+.2f}%|")
 t+=['','每一块只采用预先锁定的一种次序。前后分组的组成、种子和负载有差异，不能单独识别顺序的因果影响。分母很小时请查看逐块记录。','[历史分块效应](../raw/old_cluster_sensitivity.csv) · [新面板效应](../raw/new_cluster_sensitivity.csv) · [执行次序](../raw/ordering.csv)']
 (R/'W48_Sensitivity.md').write_text('\n'.join(t)+'\n')
if __name__=='__main__':main()
