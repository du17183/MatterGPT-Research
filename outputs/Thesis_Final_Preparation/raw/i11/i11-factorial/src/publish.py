from factors import *
from pathlib import Path
R=B/'report'
t=rows();f=formal_rows(t);s=read(A/'summary.json');sm=s['aggregate'];stats=s['bootstrap'];eff=stats['effects'];h=stats['performance']
F={r['block']:r for r in csv.DictReader((A/'factorial.csv').open())}
slot=list(csv.DictReader((A/'slots.csv').open()))
def tbl(head,data):
 return '\n| '+' | '.join(head)+' |\n|'+('|'.join(['---']+['---:']*(len(head)-1)))+'|\n'+''.join('| '+' | '.join(str(v) for v in row)+' |\n' for row in data)+'\n'
def text(name,x):(R/(name+'.md')).write_text(x)
def pct1(v):return f'{v:+.2f}%'
def sec(v):return f'{v:.3f}'
def sgn(v):return f'{v:+.3f}'
def ci(v,suffix=''):
 return ' 至 '.join(('%+.2f'%q if suffix else sgn(q))+suffix for q in v)
def pair(g,x):return str(g['fixed'][x])+' → '+str(g['auto'][x])
def fmt(a):return f"{a['unique']} / {a['seconds']:.3f} / {a['rate']:.2f}"
def perf(i):
 q=s['round'+str(i)]
 panels=q['panels']
 data=[];guards=[]
 for z in sorted(panels):
  g=f[z];v=panels[z];u=g['auto'];w=g['fixed']
  data.append([tag(z),loads[u['load']],u['seed'],fmt(w),fmt(g['six']),fmt(u),pct1(v['gain_fixed']),pct1(v['gain_six']),sgn(v['time_margin']),'通过' if v['performance'] and v['quality'] else '未过'])
  guards.append([tag(z)]+[pair(g,x) for x in ('valid','eform','gap','joint','unique','full')]+['通过' if v['quality'] else '未过'])
 ga=q['gate']
 return f"""
## 第 {i} 轮

{tbl(['组','负载','起始种子','固定版','原六候选','完整方案','对固定','对原六','时间余量秒','速度与质量'],data)}
{tbl(['组','合理','形成能','带隙','联合唯一','合理唯一','满三组成','护栏'],guards)}
本轮逐组速度通过 {sum(v['performance'] for v in panels.values())}/6，质量通过 {sum(v['quality'] for v in panels.values())}/6。合并吞吐高于两基线至少 5% 的判定为 {ga['five']}。高于 DP 的判定为 {ga['prior']}。与原六候选等预算的质量不退判定为 {ga['same']}。本轮综合判定为 {'通过' if q['passed'] else '未过'}。
"""
def report():
 text('Formal',"""# 两轮正式验收

主方法为开启全部 D、P、C 的 I11，主基线为原固定共享快版。每格按合理唯一 CIF 数量 / 冷启动到最后 D4 的秒数 / 合理唯一 CIF 每分钟排列。时间余量等于当前交付量 × 固定版时间 / (1.10 × 固定版交付量) 减去当前时间。判定严格使用未舍入值，余量须为正。正式六组必须逐组 >10%，两轮分别列出，不能互补或以平均代替。另列对原六候选的同预算速度变化。

质量表从固定版到完整版。每组 24 槽，原门槛要求合理数、形成能命中、带隙命中、按 E3 去重的联合命中均不下降。命中采用冻结代理计算。另列合理唯一和每个组成交足三份的数量。
"""+perf(1)+perf(2)+"""
## 负载构造

按历史抽样器先抽满 48 个全新约化组成，未根据任何生成或计时结果替换。二、三、四元组成各自按输入声明的原子数排序，分三段后交替分到同档两个组，各组二元 2、三元 4、四元 2。这里只用生成前已知的原子声明分档。每组内固定顺序；两轮每组用不同起始种子，组内逐组成加一。重负载不保证每次都最慢。
"""+tbl(['组','档','原子总数','最小至最大','种子 1','种子 2'],[[k[-1].upper(),loads[a['load']],sum(a['atoms']),str(min(a['atoms']))+' 至 '+str(max(a['atoms'])),*a['seeds']] for k,a in rosters().items()])+"""
独立性限定在可核查的历史集合。[名单核对](../raw/independence.json) 另核对 3,476 个历史约化组成和 3,192 个可提取的历史种子值，本次 48 个组成与 96 个采样种子均无交叉。相同组成两轮存在相关性，不能把 96 个任务计成 96 个独立组成。

## 同随机带重复冷启动

A、C、E 分别代表轻、中、重的预指定复测组。均复用第 1 轮种子，只运行固定、原六、DP 和完整版。复测不计入正式汇总。正时间差代表复测更慢。
"""+tbl(['组','方法','交付','初次秒','复测秒','差秒','自身吞吐变化','复测对固定','复测对原六'],[[r['block'].split(':')[0][-1].upper(),labels[r['arm']],r['unique'],sec(r['first']),sec(r['repeat']),sgn(r['delta']),pct1(r['gain']),pct1(r['vs_fixed']),pct1(r['vs_six'])] for r in s['repeat']])+"""
[预注册](../config/protocol.json) · [运行顺序、种子及各臂时间](../raw/timing.csv) · [逐组成结果](../raw/per_target.csv) · [重构槽回执索引](../raw/slots.csv)
""")
def factable():
 return tbl(['开关','单开省时','从完整移除的代价','四背景平均','配对 95% 区间','正收益块','归因秒数'],[[j,sgn(eff[j+'_alone']['mean']),sgn(eff[j+'_remove']['mean']),sgn(eff[j+'_average']['mean']),ci(eff[j+'_average']['lohi']),str(eff[j+'_average']['wins'])+'/12',sgn(eff[j+'_shapley']['mean'])] for j in 'DPC'])
def conditional():
 return tbl(['开关','其余关闭','只开另一项','只开第三项','两项均开','第一轮平均','第二轮平均'],[[j,sgn(eff[j+'_alone']['mean'])]+[q+' '+sgn(eff[j+'_with_'+q]['mean']) for q in 'DPC' if q!=j]+[sgn(eff[j+'_remove']['mean']),*map(sgn,eff[j+'_average']['by_round'])] for j in 'DPC'])
def contrasts():
 return tbl(['方法','交付','总秒','份/分','该臂对固定过线','完整版对该臂','配对 95% 区间','完整版胜场'],[[labels[n],sm[n]['unique'],sec(sm[n]['seconds']),f"{sm[n]['rate']:.2f}",str(h[n]['threshold'])+'/12',pct1(h[n]['net']) if n!='auto' else '—',ci(h[n]['lohi'],'%') if n!='auto' else '—',str(h[n]['wins'])+'/12' if n!='auto' else '—'] for n in names])
def interactions():
 return tbl(['交互','均值秒','配对 95% 区间','轻','中','重'],[[k,sgn(eff[k+'_interaction']['mean']),ci(eff[k+'_interaction']['lohi']),*map(sgn,eff[k+'_interaction']['by_load'].values())] for k in ('DP','DC','PC','DPC')])
def stage(t):
 return tbl(['方法','几何就绪','D4 开始初始化','D4 初始化耗时','D4 就绪','P0 服务之和','末个 B3','之后余时','最后交付'],[[labels[n]]+[sec(st.mean(r[n][q] for r in t.values())) for q in ['ready','d4_begin','d4_setup','d4_ready','p0_service','last_b3','residual_after_b3','seconds']] for n in names])
def verify():
 def entry(n):
  q=[x for x in slot if x['arm']==n and x['k']!='2']
  return [labels[n],sm[n]['proposals'],len(q),sum(x['reached_b3']=='True' for x in q),sum(int(x['recorded_traces']) for x in q),sum(int(x['physical']) for x in q),sum(bool(x.get('file_sha')) for x in q),sm[n]['guard_count'],f"{sm[n]['rss']:.1f}"]
 return tbl(['方法','提议','计费槽','B3 回执','求解轨迹','物理标量评价','CIF 文件','保护触发','峰值 MiB'],[entry(n) for n in names])

def load_table():
 data=[]
 for l in loads:
  t=s['load'][l];a=t['auto'];u=t['six']
  by=[r for r in f.values() if r['six']['load']==l]
  data.append([loads[l],round(u['tok']/4),sec(u['b3']/4),*(sgn(eff[j+'_average']['by_load'][l]) for j in 'DPC'),*[pct1(pct(a['rate'],t[n]['rate'])) for n in ['fixed','six','dp','ordinary']],str(sum(r['auto']['rate']>r['ordinary']['rate'] for r in by))+'/4'])
 return tbl(['输入','六候选前向词元/块','原六 B3 服务秒/块','D 省秒','P 省秒','C 省秒','对固定','对原六','对 DP','对普通','胜普通'],data)
def load_pairs():
 return tbl(['组轮','D 平均秒','P 平均秒','C 平均秒','DPC 对原六省秒','DPC 对普通省秒','DPC 对普通吞吐'],[[tag(z),*[sgn(float(F[z][j+'_average'])) for j in 'DPC'],sgn(f[z]['six']['seconds']-f[z]['auto']['seconds']),sgn(f[z]['ordinary']['seconds']-f[z]['auto']['seconds']),pct1(pct(f[z]['auto']['rate'],f[z]['ordinary']['rate']))] for z in sorted(f)])
def robustness():
 out=[]
 for b in sorted(rosters()):
  groups={z:r for z,r in f.items() if z.split(':')[0]!=b};a=summaries(groups)
  out.append([b[-1].upper()]+[pct1(pct(a['auto']['rate'],a[n]['rate'])) for n in ('fixed','six','dp','ordinary')]+[sgn(st.mean(float(F[z][j+'_average']) for z in groups)) for j in 'DPC'])
 return tbl(['移去','对固定','对原六','对 DP','对普通','D 秒','P 秒','C 秒'],out)
def factorial():
 text('Ablation',"""# 三因素消融与可复现性

D 表示从已初始化的 CPU 几何进程派生 D4。关闭后使用独立进程预加载相同 D4 脚本。P 表示 P0 仅计算目标能量，关闭则保持原力与应力求导接口。C 表示启用上轮封存的自动裁剪，关闭则按原路径导入。D、P、C 的八种组合都使用六候选及相同三槽路由。另加固定共享快版和 DP 加普通延迟加载两个对照。普通延迟加载只推迟可安全推迟的显式导入，保留其他间接加载路径。

## 两轮联合描述

每一臂有 12 个配对块。总交付和总时间相除得到合并吞吐，不代表逐组验收。过线列只统计相对固定版的严格吞吐条件，未将其他臂升级为主方法。
"""+contrasts()+"""
## 如何拆开三个机制

以整块交付秒数衡量节约，正值越大越好。单开为只开这一项相对原六候选的差。移除代价是在全开基础上关掉这一项所增加的时间。平均效应为枚举另外两项的四种状态，分别用关减开再等权平均。最后一列采用 Shapley 分解，对三项加入顺序的六种排列平均分配时间节约，三项相加严格等于原六至完整版的平均总节约。它是组合内的算术分配，不证明通用因果关系。
"""+factable()+conditional()+"""
## 交互

两因素交互为 T10 + T01 − T00 − T11，再对第三因素的两种状态取平均。正值表示联合节约超过两个单项节约之和，负值表示相互覆盖。三因素项为 C 开和关时 DP 交互的差。
"""+interactions()+"""
## 流水线时间证据

各列为每块均值，单位为秒。时刻相对整条流水线冷启动。P0 服务取 predictions.jsonl 中每个有效请求的 wall_s 之和，不含初始化与排队。D4 初始化耗时是两种启动路径各自的同一预加载边界。各阶段并行重叠，不能把它们的节约直接相加。末个 B3 与之后余时恰好构成最终墙钟时间。
"""+stage(f)+"""
## 按输入负载检验泛化

原子数只用于事前分层。前向词元取各候选 forward 之和，B3 服务取所有槽的实测时长之和，包含多核重叠。按每档两个组成组、每组两种种子计算。每档只有两个独立组，结果属于描述性负载比较。
"""+load_table()+load_pairs()+"""
## 对单个组成组的敏感性

同时移去该组的两轮及全部方法，再复算其余五组。每行都仅用于诊断，验收不丢弃任何组。
"""+robustness()+"""
## 一致性、预算与统计单位

以下只含两轮主试验。入口判退仍计一个槽。单一几何工作进程最高 RSS 取各槽回执最大值，不代表全机峰值。所有臂安装同一邻居保护。非空轨迹统计的是求解阶段，CIF 文件数不直接等于最终合理唯一交付。
"""+verify()+"""
以原六候选为参照，核对同预算的生成文本、条件、随机带、前向计数、排序与三槽队列，继续核对 B3 输入、轨迹和物理标量评价、落盘 CIF 摘要、代理值和模型标识、E3 类、结构距离及 D4 选中 ID。固定共享快版只要求三条提议与原六前 3 条一致。未直接导出 KV 张量。实际差异见 [差异清单](../raw/differences.json)。

区间以 6 个原始组成组为整群，保留每组两轮和所有臂，穷举 6⁶ = 46,656 个重抽序列取 2.5% 和 97.5% 分位数。速度使用交付总量与时间总量的比，消融使用配对秒差。该区间只描述这六组的波动。每组仅两个种子、各臂每种子一次冷启动，未作多重比较修正。补充的同种子重复只用于检查计时噪声。没有将组成次、槽数或 12 个配对块当作独立样本数。

[逐块效应](../raw/factorial.csv) · [各阶段拆分](../raw/component_effects.csv) · [结构交付差值](../raw/delivery_delta.csv) · [槽来源](../raw/slot_origin.csv) · [完整汇总](../raw/summary.json)
""")
if __name__=='__main__':
 report();factorial()
