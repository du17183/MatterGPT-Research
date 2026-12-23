"""Build Markdown tables from the sealed paired measurements."""
from common15 import *
arms=read(K/'protocol.json')['arms']
def table(header,rs):
 return '| '+' | '.join(header.split())+' |\n|'+('|'.join(['---']+['---:']*(len(header.split())-1)))+'|\n'+'\n'.join('| '+' | '.join(map(str,r))+' |' for r in rs)+'\n'
def wr(name,t): (J/(name+'.md')).write_text(t)
def f(t,k,d=2):
 return f"{float(t[k]):.{d}f}" if t[k] else '—'
def pct(t,k,n='slots'):
 return f"{100*int(t[k])/int(t[n]):.2f}%"
def ci(t):
 return f"{float(t['estimate']):+.2f} [{float(t['lo']):+.2f}, {float(t['hi']):+.2f}]"
w=list(rows(J/'summary.csv'));xs=list(rows(J/'strata.csv'))
s=table('臂 严格原图 整图覆盖 覆盖节点比例 C2 双检 双检率 连通满秩 规范图类 池均图类',[[t['arm'],t['raw_valid'],t['covered'],pct(t,'node_ok','node_n'),t['c2'],t['native_parse'],pct(t,'native_parse','proposals'),t['eligible'],t['graph_unique'],round(int(t['graph_unique'])/96,3)] for t in w])
s+='\n'+table('臂 B3实调 合理 合理唯一 唯一率 满额池 形成能 带隙 联合 联合唯一 距离 有效对数',[[t['arm'],t['b3_calls'],t['reasonable'],t['unique'],pct(t,'unique'),t['full'],pct(t,'energy'),pct(t,'gap'),pct(t,'joint'),t['joint_unique'],f(t,'distance',5),t['dist_n']] for t in w])
s+='\n'+table('臂 批前向 通道前向 生成秒 捕获秒 双检秒 重构工作者秒 B3内部秒 D4秒 冷时秒 唯一/min',[[t['arm'],t['forward'],t['lanes_forward']]+[f(t,k) for k in ['gen','capture','check','b3','b3_inner','d4','cold','rate']] for t in w])
s+='\n'+table('臂 空池 筛除槽 重构后不合理或无解 三维去重损失 交付',[[t[k] for k in ['arm','failed_pools','filtered','recon_nonreasonable','duplicate','unique']] for t in rows(J/'losses.csv') if t['group']=='all'])
wr('system',s)
s=table('面板 种子 方法 槽 双检 覆盖完整 合理 唯一 能量命中 带隙命中 联合命中 距离 生成秒 冷时秒 唯一/min',[[{'reference':'代表','all':'全部','hard':'困难'}[g],sd,a]+[t[k] for k in ['slots','native_parse','covered','reasonable','unique','energy','gap','joint']]+[f(t,'distance',5),f(t,'gen'),f(t,'cold'),f(t,'rate')] for g in ('all','reference','hard') for sd in ('both','14031','14047') for a in arms for t in xs if (t['group'],t['seed'],t['arm'])==(g,sd,a)])
wr('by_seed',s)
groups=['all','reference','hard','simple','medium','binary_repeat','complex_multi','large','proxy_multi']
def groupname(g):return dict(zip(groups,['全部','代表','困难','简单','中等','重复风险','复杂多重边','大图','全样本多重边标签']))[g]
s=[]
for g in groups:
 for sd in ('both','14031','14047'):
  v={t['arm']:t for t in xs if t['group']==g and t['seed']==sd}
  s.append([groupname(g),sd,v['A3']['slots']]+[v[a]['unique'] for a in arms])
wr('stratified',table('分层 种子 槽 '+' '.join(arms),s))
s=[]
for t in rows(J/'effects.csv'):
 if t['metric']!='unique' or t['group'] not in groups:continue
 s.append([groupname(t['group']),t['seed'],t['ref'],t['n'],t['win']+'/'+t['tie']+'/'+t['loss'],ci(t)])
wr('effects',table('分层 种子 对照 组成 胜/平/负 槽交付率差pp及95%区间',s))
s=[]
for t in rows(J/'match_counts.csv'):
 if t['group'] in groups:s.append([groupname(t['group']),t['seed']]+[t[k] for k in ['ref','shared','added','lost','net','uncertain','asym','errors']])
wr('changes',table('分层 种子 对照 保留 新增 丢失 净增 未决上界 单向 异常',s))
s=[]
for t in rows(J/'time_effects.csv'):
 if t['metric']=='rate_pct':s.append([groupname(t['group']),t['seed'],t['ref'],t['blocks'],ci(t)])
wr('timing',table('分层 种子 对照 组成块 吞吐相对差%及95%区间',s))
s=[]
for t in rows(J/'paired_blocks.csv'):
 s.append([t['block'],t['seed']]+[t[k+'_N']+' / '+f(t,k) for k in arms])
wr('blocks',table('块 种子 '+' '.join(arms),s))
