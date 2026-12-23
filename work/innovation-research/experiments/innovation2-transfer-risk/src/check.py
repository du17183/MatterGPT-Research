from shared import *
from policy import treelearn,arrays
import sklearn,scipy,importlib.metadata as im
def main():
 for f in CFG.glob('*.sha256'):seal(f)
 outcomes=read(OUT/'jv_outcomes.csv');first=[r for r in outcomes if r['bank']=='First']
 assert len(first)==512 and Counter(r['direction'] for r in first)==dict(GAIN=13,LOSS=48,TIE=451)
 cases=read(OUT/'cases61.csv');truth={r['target']:r for r in cases}
 assert set(truth)=={r['target']for r in first if r['delta']!='0'}
 w=read(OUT/'winning_assignments.csv')
 assert set(truth)==set(r['target']for r in w)
 assert all(int(r['lost_family_rank'])>6 for r in w if r['blocked']=='rank')
 assert not set(tuple(z['formula']) for z in get(D/'external_queries.json'))&set(tuple(z['formula'])for z in get(D/'queries.json')+get(D/'catalog.json'))
 # Second implementation of exact depth <= 2 thresholds. Compare optimum objective for each feature family.
 X,Y,ft,F,J,I,meta=arrays();a=J&I;assert int(a.sum())==512
 for row in read(OUT/'oracle_rules.csv'):
  if row['bank']!='First' or row['depth']!='2':continue
  names=[n for n in ft if n[0] in row['family']];x=X[a][:,[ft.index(n)for n in names]]
  _,(pred,name)=treelearn(x,Y[a],names,x)
  assert Y[a]@pred==int(row['train_max'])-187
  print(row['family'],'exhaustive optimum cross-check',int(Y[a]@pred))
 y={r['target']:int(r['delta']) for r in first}
 scores=defaultdict(dict)
 for r in read(OUT/'held_predictions.csv'):
  if r['bank']!='First':continue
  assert int(r['choose_U'])==(float(r['score'])>.5)
  scores[r['mode'],r['family'],r['model']][r['target']]=float(r['score'])
 frontier=[];live=[]
 for r in read(OUT/'held_summary.csv'):
  mode,fam,m=r['mode'],r['family'],r['method'];s=scores[mode,fam,m]
  assert set(s)==set(y)
  assert sum(y[t]for t in y if s[t]>.5)+187==int(r['total'])
  loss=[s[t]for t in y if y[t]==-1];gain=[s[t]for t in y if y[t]==1]
  ranks=sorted(set(loss+gain),reverse=True)
  def counts(t):return (sum(z>=t for z in gain),sum(z>=t for z in loss))
  pairs=[(0,0)]+[counts(t) for t in ranks]
  assert 187+max(w-l for w,l in pairs)==int(r['oracle_score_ceiling'])
  # Ties stay together, threshold optimistic and not deployable.
  req={f'min_lost_for_{q}_wins':min(l for w,l in pairs if w>=q)for q in [10,11,12,13]}
  frontier.append(dict(mode=mode,family=fam,model=m,max_gain_no_loss=max(w for w,l in pairs if l==0),**req))
  if mode=='JV_OOF' and fam=='QD' and m=='ExtraTrees':
   for t in sorted(y,key=lambda t:(-s[t],t)):
    if y[t]:
     v=truth[t];live.append(dict(target=t,formula=v['formula'],outcome=event(y[t]),score=s[t],choose_U=int(s[t]>.5),causes=v['causes'],wins8=v['wins_random8'],losses8=v['losses_random8']))
 assert len(live)==61 and len(scores)==len(frontier)==34
 emit(OUT/'score_frontier.csv',frontier);emit(OUT/'rank_61.csv',live)
 print('min lost when recovering ten via retrospective thresholds',min(v['min_lost_for_10_wins'] for v in frontier))
 print('versions',sys.version.split()[0],{x:im.version(x) for x in ['numpy','scipy','scikit-learn','pymatgen']})
 # human-readable case list, no tuning
 why={'full_excludes_nonbijective':'满六，不能补入','rank':'排到六名后','donor_min_tie':'同源代价平分','donor_min_lower':'同源更低代价替代'}
 how={'merge':'合并','split+merge':'拆分与合并','split':'拆分','bijection':'一一替换'}
 buf=['# 61 个目标逐项复核','','以原 1,000 份参考库的保守补位 C 与整轨道分配 U 比较。序号为获胜方法中通过双向匹配的位置。每行一个目标，任意位置命中即记一次。随机库得失列为另 8 套参考库中 U 单独命中与 C 单独命中的次数，剩余为平局。评分来自 QD 极端随机树分组折外预测，0.5 以上切换 U。它是诊断分数，非经认证的置信度。','','[来源与替换细节](results/winning_assignments.csv) · [各路候选与预测](results/cases_scored.csv) · [全部 512 个目标的双向复核](results/reverified.csv)']
 for kind,title in [('GAIN','U 新增的 13 个目标'),('LOSS','U 丢失的 48 个目标')]:
  buf.extend(['','## '+title,'','| JARVIS ID | 约分式 | 命中位置 | 分配 | 另一方法未命中原因 | 随机库得 / 失 | 折外分数 |','|---|---|---:|---|---|---:|---:|'])
  for v in live:
   if v['outcome']!=kind:continue
   z=truth[v['target']];reason='、'.join(why[x] for x in z['causes'].split('|'));x='、'.join(dict.fromkeys(how[x] for x in z['winning_assignment_types'].split('|')))
   buf.append('| '+' | '.join([v['target'],v['formula'],z['hit_positions'].replace('|','、'),x,reason,str(v['wins8'])+' / '+str(v['losses8']),format(v['score'],'.4f')])+' |')
 (BASE/'Cases.md').write_text('\n'.join(buf)+'\n')
 print('PASS')
if __name__=='__main__':main()
