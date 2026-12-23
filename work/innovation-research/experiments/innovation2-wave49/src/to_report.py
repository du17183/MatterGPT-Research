from report49 import *
def main():
 steps=rows('stage_effects.csv');observed=rows('policy_observed.csv')
 z=read(A/'policy_audit.json')
 q=['''# W49-A　哪些机制改变了最后交付

## 历史基线究竟差在哪里

W48 原日志中，通用组合相对 I11 的几何就绪时间总差为 7.450 秒，末槽返回总差为 8.992 秒，末槽之后 I11 多花 2.701 秒，净差 6.291 秒。前两项不能相加。W49-A 不沿用历史时延，将 D4 计划函数直接固定，仅改变 P 和 C，并记录各自的行为。

|阶段|普通延迟掩码|自动掩码|开放全部动作|普通 / 自动 / 全开校准中位秒|每次去掉一轮后所选掩码|
|---|---:|---:|---:|---:|---|''']
 for s in ['geom','p0','alignn']:
  r=z[s];labels=['ordinary','auto','all_actions']
  q.append('|'+s+'|'+'|'.join(r[v]['mask'] for v in labels)+'|'+' / '.join(f"{r[v]['calibration_median']:.3f}" for v in labels)+'|'+' / '.join(r['omit_one'])+'|')
 q+=['''
每阶段掩码为冻结动作表的二进制位集合所对应的十进制整数。表中时间来自选择这些掩码时使用的 54 条历史记录，不能视为新独立验证。对比全开方案只用于解释动作集合，W49-A 没有跑第五个端到端方法。

* 几何阶段普通策略已延迟 dimensionality 和 pyplot。自动策略加上对指定 torchmetrics 消费者关闭绘图能力探测。
* P0 普通策略没有追加动作。自动策略同样关闭指定绘图能力探测。
* ALIGNN 普通策略延迟三个显式导入。自动策略保留 pyplot 与 sklearn.linear_model 的延迟，恢复 sklearn.metrics 的普通导入。这里只差一个开关。

[原菜单](../../innovation2-i11-rescue/config/menu.json) · [动作复算](../raw/policy_audit.json) · [实际运行跟踪](../raw/stage_traces.csv)

这给出了可证伪的替代解释。对几何和 P0，固定启用所有已有动作就能重现自动策略。对 ALIGNN，三轮全样本选择为 6，每次去掉其中一轮都会选择 7。旧规则先保留距最小中位数不超过 60 毫秒的子集，再选动作较少者。这个选择对有限校准样本敏感。对某组动作有利的证据，不能归于发现它的搜索过程。

## 每阶段实际加载情况

表中次数按每种方法 24 次运行计。能力开关数按一次进程内记录的调用统计。符号延迟只在建模范围内安装，plt 取已加载 matplotlib.pyplot 的实际标记。几何阶段未记录 sklearn，记为未知。

|阶段|臂|plt 已载入|sklearn 已载入|能力开关数范围|初始化均秒|P0 子图处理均秒|
|---|---|---:|---:|---:|---:|---:|''']
 for t in observed:
  q.append(f"""|{t['stage']}|{t['arm']}|{t['plt_count']}|{t['sklearn_count'] if t['stage']!='geom' else '未知'}|{t['caps_min']}–{t['caps_max']}|{float(t['elapsed']):.4f}|{float(t['compile_s']):.4f}|""" if t['compile_s'] else f"""|{t['stage']}|{t['arm']}|{t['plt_count']}|{t['sklearn_count'] if t['stage']!='geom' else '未知'}|{t['caps_min']}–{t['caps_max']}|{float(t['elapsed']):.4f}|—|""")
 q+=['''
P0 子图处理时间包含 freeze 或 optimize_for_inference 的实测调用，不含前面的权重读入。初始化包括子图处理。P0 预测服务与 ALIGNN 预测服务还可重叠于 B3 重构，阶段统计不能作为独立增益直接求和。

## 从启动到交付的时间分解

每次运行用同一时钟划分三段。第一段到几何进程就绪，第二段从就绪到最后一个槽返回，第三段从末槽返回到最后 D4 交付。表内正差表示 I11 的时段更短，负差代表该段更长。前两段相加得到末槽提前量。这里讨论的是时间落在哪个阶段，无法据此直接判定底层争用原因，也不表示 B3 内核被修改。

|规模|效应|几何就绪提前|就绪至末槽缩短|末槽提前|末槽后缩短|总节时|
|---|---|---:|---:|---:|---:|---:|''']
 for l in ('overall','n08','n16'):
  v={r['metric']:r for r in steps if r['load']==l}
  for h in ('G','P','C'):
   s=float(v['ready'][h]);t=float(v['last_b3'][h]);j=float(v['residual_after_b3'][h]);T=float(v['seconds'][h])
   assert math.isclose(t+j,T,abs_tol=1e-7)
   q.append('|'+l+'|'+h+'|'+'|'.join(show(a,4) for a in [s,t-s,t,j,T])+'|')
 ev=rows('last_event.csv')
 q+=['''
最后完成的已观测前置事件取各实际交付池中的 B3 槽、P0 与 ALIGNN 任务结束时刻及 D4 预热结束时刻的最大值。若没有可交付结构的池出现，未交付池不进入这一分类，但仍计入槽位和预算。代理等待上游输入的影响仍可能包含在最晚完成事件里。

|组成数|方法|B3 最晚|P0 最晚|ALIGNN 最晚|D4 预热最晚|D4 请求等待预热的均秒|
|---|---|---:|---:|---:|---:|---:|''']
 for m in ('8','16'):
  for n in arms:
   g=[r for r in ev if r['N']==m and r['arm']==n]
   assert len(g)==12
   ct=collections.Counter(r['last_observed'] for r in g)
   q.append(f"|{m}|{n}|"+'|'.join(str(ct[l]) for l in ('b3','p0','alignn','ready'))+f"|{st.mean(float(r['d4_wait']) for r in g):.5f}|")
 q+=['''
## 保留的反例

8 组成 B 面板同一条采样带的 S3 对 S0 在第一遍慢约 0.278 秒，反序慢约 0.277 秒。两遍末槽各提前约 0.472 和 0.518 秒，末槽至交付的后续时间却分别增加约 0.750 和 0.795 秒。该例说明更早完成几何准备不保证最后交付也更早。是否由某个特定库的加载独自导致仍未知。

[逐次窗口](../raw/windows.csv) · [阶段差值](../raw/stage_effects.csv) · [最晚事件](../raw/last_event.csv) · [W48 时间复核](../raw/W48_recomputed.json)''']
 (R/'W49A_Mechanisms.md').write_text('\n'.join(q)+'\n')
if __name__=='__main__':main()
