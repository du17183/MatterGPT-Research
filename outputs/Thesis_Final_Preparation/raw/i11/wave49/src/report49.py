from effects49 import *
R=B/'report'
def rows(n):return list(csv.DictReader((A/n).open()))
def show(x,p=3):return f'{float(x):+.{p}f}'
def main():
 z=read(A/'effects.json');d=z['descriptive'];c=z['contrasts']
 data=rows('totals.csv');allarm={q['arm']:q for q in data if q['group']=='overall'}
 ai={d0['arm']:d0 for d0 in rows('independent.csv')}
 real=rows('independent.csv')
 def sumf(n,q):return sum(int(r[q]) for r in real if r['arm']==n)
 t=['''# W49-A　四臂归因与配对结果

四组全部固定共享 D4，通用推理优化使用 optimize_for_inference，I11 的推理实现用 freeze。导入策略切换固定配置。所有比例用未舍入的时间计算。S3 是关闭计划开销后的受控版本。[实验设计](W49A_Design.md) · [统计脚本](../src/effects49.py)

## 1　完整成本与交付

|方法|推理 / 导入|提议|计费槽 / 实进 B3|合理数 / 合理唯一|形成能 / 带隙 / 联合唯一|累计秒|份/分|对 S0|
|---|---|---:|---:|---:|---:|---:|---:|---:|''']
 for n,r in allarm.items():
  method=('通用' if n in ['S0','S2'] else 'freeze')+' / '+('普通' if n in ['S0','S1'] else '自动')
  t.append(f"|{n}|{method}|{r['proposals']}|{sumf(n,'slots')} / {sumf(n,'b3')}|{r['valid']} / {r['unique']}|{r['eform']} / {r['gap']} / {r['joint']}|{float(r['seconds']):.3f}|{float(r['rate']):.2f}|{show(r['vs_s0_pct'],2)}%|")
 t+=['',f"""每臂 144 个不同组成，重复一遍，共 288 个组成次。每个组成内部按冻结逻辑去重，重复测量的数量仍计入吞吐分母对应的工作量。每臂单遍交付 {int(allarm['S0']['unique'])//2} 份。重复运行没有生成额外独立样本。

四臂共 96 次冷启动、6,912 条提议、3,456 个计费槽。每臂 {sumf('S0','traces')} 个槽记录到非空轨迹，物理标量评价 {sumf('S0','physical'):,} 次，核对实际 CIF 文件 {sumf('S0','cif_files')} 份。四臂和两遍之间，采样记录、路由、求解摘要、预算、端点、代理值、结构距离、E3 和 D4 的已核对字段差异为零。高内存保护共触发 {sum(int(a['guard_count']) for a in allarm.values())} 次。质量均为冻结评价流程下的结果，不代表外部物理实验认证。

## 2　按规模、遍次及执行先后检查

|分组|四臂配对数|S3 快于 S0|S3 吞吐相对 S0|组合节时 G|推理 P|导入 C|交互 I|
|---|---:|---:|---:|---:|---:|---:|---:|"""]
 for k,l in zip(('overall','n08','n16','first','reverse','S3_before_S0','S3_after_S0'),('合并','8 组成','16 组成','第一遍','反序','S3 先运行','S3 后运行')):
  x=d[k];t.append(f"|{l}|{x['blocks']}|{x['wins']}|{x['gain']:+.2f}%|"+'|'.join(show(x[q]) for q in ['G','P','C','I'])+'|')
 t+=['',f"""S3 相对 S0 合并吞吐 {z['overall_gain']:+.2f}%，面板分层重抽样的 95% 描述区间为 {z['interval_gain'][0]:+.2f}% 至 {z['interval_gain'][1]:+.2f}%。耗时降幅 {z['saved_fraction']:+.2f}%。24 个四臂配对中净节约 {z['time_saved']:+.3f} 秒，按两条加入路径等权分摊，P 为 {z['components']['P']:+.3f} 秒，C 为 {z['components']['C']:+.3f} 秒。这些是新实验内的对照差，不能将旧 W48 的 3.14% 机械套入这个比例。

## 3　预注册的主效应与诊断性对照

秒数正值为节时。每个独立面板先合并正反两遍，之后按面板统计。只对 G、P、C 的三个事先指定问题作多重校正。

|因素|平均秒|95% 描述区间秒|均值为正的面板|两遍都为正|双侧翻转比例|Holm 校正|重复证据|
|---|---:|---:|---:|---:|---:|---:|---|
""".rstrip()]
 for q,l in [('G','G 组合'),('P','P 推理'),('C','C 导入'),('I','I 交互'),('P_ordinary','普通导入下 P'),('P_auto','自动导入下 P'),('C_jit','通用推理下 C'),('C_freeze','freeze 下 C')]:
  v=c[q]
  tags=f"{v['p']:.5f}|{v['adjusted']:.5f}|"+('达到' if v['criterion'] else '未达到') if q in primary else '—|—|诊断'
  t.append(f"|{l}|{v['mean']:+.4f}|{v['lo']:+.4f} 至 {v['hi']:+.4f}|{v['positive']}/12|{v['joint_positive']}/12|{tags}|")
 t+=['''
判读依据为区间下界大于零、校正翻转比例小于 0.05，两个规模和两遍的平均效应分别为正。四项需同时满足。负效应或未达标均不能解释成两种方法已被证明等效。区间按两个规模各六面板进行 50,000 次重抽样。符号翻转按 12 个面板枚举，存在不同负载和时序扰动，解释以假设成立为限。

## 4　面板明细

S0 至 S3 为两次冷启动平均秒。每面板提供同一条采样带上的正向和反向两次观测。百分比均对 S0。

|面板|起始种子|每遍唯一|S0|S1|S2|S3|首遍增幅|反序增幅|合并增幅|P 秒|C 秒|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|''']
 for r in rows('panels.csv'):
  t.append(f"|{r['block']}|{r['seed']}|{r['U']}|"+'|'.join(f'{float(r[n]):.3f}' for n in arms)+'|'+'|'.join(f'{float(r[q]):+.2f}%' for q in ('pct1','pct2','pct'))+f"|{show(r['P'])}|{show(r['C'])}|")
 sensitivity=read(A/'incident_sensitivity.json')
 clean=sensitivity['all'];large=sensitivity['large']
 t+=['',f"""## 5　控制进程中断及敏感性

第一遍 n16-c 的 S3 和 n16-a 的 S2 运行时，外部控制进程收到终止信号，计算子进程均正常完成。复核原始回执后按原顺序从下一臂继续，没有替换结果或补跑。之后日志改为实时输出。96 次运行逐一核对，原计划启动、结束和时钟均完整。两次中断影响不能完全排除，包括对下一项的系统缓存和争用影响。

主结果保留全样本。事后剔除上述面板的全部两遍四臂，剩 {clean['kept']} 个面板，相对 S0 吞吐 {clean['pct']:+.2f}%，G、P、C 平均分别为 {clean['G']:+.3f}、{clean['P']:+.3f}、{clean['C']:+.3f} 秒。剩余 {large['kept']} 个 16 组成面板吞吐 {large['pct']:+.2f}%。该敏感性检查不参与判定。逐一剔除任一面板，G 的均值范围为 {c['G']['loo_min']:+.3f} 至 {c['G']['loo_max']:+.3f} 秒。

各臂相同输入两遍的耗时绝对差中位数为 """+'、'.join(f"{n} {q['repeat_median_absolute']:.3f} 秒" for n,q in z['noise'].items())+'。这组值描述重测波动，不能用来代替效应区间。','',
 '[四臂逐次表](../raw/rounds.csv) · [逐面板](../raw/panels.csv) · [逐组成](../raw/per_target.csv) · [逐槽](../raw/slots.csv) · [顺序检查](../raw/ordering.csv) · [干扰日志](../logs/controller.log) · [重抽样与检验](../raw/effects.json)']
 (R/'W49A_Results.md').write_text('\n'.join(t)+'\n')
if __name__=='__main__':main()
