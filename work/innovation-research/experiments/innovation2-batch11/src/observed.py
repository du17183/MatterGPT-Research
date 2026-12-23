"""Observe dev-A only. Upper value conditional on fixed input replay and crediting all altered pools full yield."""
from assess import *
from c2check import Graph,key
import functools,collections
@functools.lru_cache(None)
def cls(t):return Graph.parse(t).quotient()
def inspect(p):
 w=p['proposals'];idx=p['selected']
 assert len(w)==6 and len(idx)==3
 vals={i:cls(t['slices']) for i,t in enumerate(w) if t['eligible']}
 return tuple((w[i]['slices'],w[i]['reconstruction_seed'],w[i]['native_parse']) for i in idx),frozenset(vals[i] for i in idx if i in vals),frozenset(vals.values())
def tab(name,rows):
 with (A/name).open('w') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def main():
 obs=[];sums=[];full=[];ids=[];roster=[];tables=[];gains=[]
 for k in range(6,12):
  p=E/f'innovation2-batch{k:02d}';r=p/'raw'
  ids.append(set(read(r/'features.json')['ids']))
  for fn in (p/'config').glob('roster-*.json'):roster.extend(key(x['raw']) for x in read(fn))
  data=list(csv.DictReader((r/'per_target.csv').open()))
  def amt(m,j,i,field='unique',g='dev-a'):return int(next(row[field] for row in data if (row['arm'],row['block'],row['k'],row['i'])==(m,g,str(j),str(i))))
  dec=read(r/'effects.json')['dev'];arms=dec['totals']
  for panel in ['dev-a','dev-b']:
   for j in range(2):
    for i in range(8):
     u=amt('six',j,i,g=panel);v=amt('six',j,i,'valid',panel)
     assert all(amt(m,j,i,g=panel)==u for m in ['rawsix','S2'])
     full.append(dict(batch=k,panel=panel,tape=j,i=i,base=u,invalid=3-v,redundant=v-u,full=u==3))
     for a in dec['decisions']:
      new=amt(a,j,i,g=panel)
      gains.append(dict(batch=k,arm=a,panel=panel,tape=j,i=i,base=u,new=new,delta=new-u))
  for n in names:
   d=p/'correction/raw' if k==9 and n in ('I17','I18') else r
   score=read(d/'scores.json')[n]
   sub=[]
   for j,h in enumerate(['screen','screen2']):
    for i in range(8):
     f=Path('proposal-ledger')/f'{i:03d}.json'
     x=read(r/h/'six'/f);y=read(d/h/n/f)
     assert all(t['tape_sha']==z['tape_sha'] for t,z in zip(x['proposals'],y['proposals'],strict=True))
     u=amt('six',j,i);m=amt('mle',j,i);l,b,q=inspect(x);t,c,z=inspect(y)
     eq=l==t
     sub.append(dict(batch=k,method=n,k=j,i=i,base=u,mle=m,cap=u if eq else 3,inputs_equal=eq,screen_base=len(b),screen_new=len(c),set_change=int(b!=c),change=len(c)-len(b),all_change=len(z)-len(q),possible=0 if eq else 3-u))
   assert sum(x['screen_new'] for x in sub)==score['routed']
   obs+=sub
   sm=lambda f:sum(x[f] for x in sub)
   needed=math.ceil(max(sm('base'),sm('mle'))*1.05)
   sums.append(dict(batch=k,n=n,base=sm('base'),mle=sm('mle'),need_A=needed,ideal_A=sm('cap'),room=sm('cap')>=needed,change=sm('change'),inputs_equal=sm('inputs_equal'),set_change=sm('set_change'),admitted=score['admit'],live=n in dec['decisions']))
 assert len(roster)==len(set(roster))==480
 assert ids[0]==ids[1]==ids[2]==ids[3] and ids[0].isdisjoint(ids[-2]) and ids[-1].isdisjoint(set.union(*ids[:-1]))
 tab('observed_pools.csv',obs);tab('headroom.csv',sums);tab('deficit.csv',full);tab('changes.csv',gains)
 s=lambda f:sum(x[f] for x in full)
 lines=['# 生成干预是否落在有损失的组成','','这里只比较同一批次、同一组成和相同随机带。第九批 I17 和 I18 使用修正版本。确认集和正式集只核对名单互斥性。全部六批共用过 480 个互异预登记组成，其中 96 个实际进入开发。','',
 '|批次|同底座交付/96|不合理或未执行|合理但未计为唯一|满额池/32|A 入槽图数增加/相同/减少|A 图集变化|A 乐观值仍不足的原型|','|---|---|---|---|---|---|---|---|']
 for k in range(6,12):
  a=[x for x in full if x['batch']==k]
  b=[x for x in obs if x['batch']==k]
  r=lambda f:sum(x[f] for x in a)
  cnt='/'.join(str(sum((x['change']>0)-(x['change']<0)==j for x in b)) for j in (1,0,-1))
  lines.append(f"|{k:02d}|{r('base')}|{r('invalid')}|{r('redundant')}|{r('full')}|{cnt}|{sum(x['set_change'] for x in b)}/320|{sum(not x['room'] for x in sums if x['batch']==k)}/20|")
 lines+=['',f"共 {len(obs)} 次方法与池的配对，有 {sum(x['set_change'] for x in obs)} 次入槽规范图集合改变。{sum(x['change']!=0 for x in sums)} 个方法改变了本批两带合计的入槽图数量。同底座累计 {s('base')}/576，缺口由 {s('invalid')} 个不合理或未执行槽和 {s('redundant')} 个合理但未计为唯一的槽构成。相同交付槽按相同请求计，不做跨种子去重。",'',
 'A 乐观值仅用于审计筛查数据。假定原生状态、按序 SLICES 和重构种子均未改变时可复用该池实测交付，其他池一律假设满额。比较同一 A 面板两带内对照与普通 MLE 较高产出的 1.05 倍向上取整。A 只占开发的一半，此计数既不是正式验收线也不是整批或跨模型上界。所有调用都保留原始判定。','',
 f"对有资格晋级的 {sum(t['live'] for t in sums)} 项完整运行，按对照是否满额分层统计。对照满额的 {sum(x['base']==3 for x in gains)} 个方法池损失 {-sum(x['delta'] for x in gains if x['base']==3)} 份，对照未满的 {sum(x['base']<3 for x in gains)} 个方法池净增 {sum(x['delta'] for x in gains if x['base']<3)} 份。方法反复使用同样的对照，数据相关，以上汇总不用于显著性检验、在线选择或估算组合收益。",'',
 '[逐池](raw/observed_pools.csv) · [原型](raw/headroom.csv) · [交付缺口](raw/deficit.csv) · [配对变化](raw/changes.csv)']
 (B/'Observed_Headroom.md').write_text('\n'.join(lines)+'\n')
 print('\n'.join(lines[6:14]))
if __name__=='__main__':main()
