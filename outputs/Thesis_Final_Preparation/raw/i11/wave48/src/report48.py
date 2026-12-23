"""Generate the transfer report from the receipt-derived tables."""
from history import *
R=B/'report'
def rows(f):return list(csv.DictReader((A/f).open()))
name={'fixed':'固定共享快版','six':'原六候选','plain':'固定共享＋直接子网','jit':'固定共享＋通用优化','auto':'I11 完整版'}
labels={'ref':'标准 8 组成','small':'4 组成','large':'16 组成','cpu3':'3 个 B3 通道','ck2':'权重 9302','ck3':'权重 9303'}
def main():
 data=read(A/'transfer.json')
 z=data['groups'];o=z['overall'];s=data['slot_details'];a=o['arms']['auto']
 t=read(A/'blocks.json')
 pairs={v['block']:v for v in rows('pairs.csv')}
 limits={v['block']:v for v in rows('conditional_limits.csv')}
 out=['''# W48-D　跨工作负载和权重的配对验证

## 设计与独立性

[预先锁定的方案](../config/protocol.json) 和 [样本清单](../config/live-seal.json) 固定后才执行生成。三个独立面板 A、B、C，每个 16 个新组成，起始采样种子分别为 813159582、813161583、813163584，每个位置递增 1。与已有 3,524 个有记录的约化组成和 3,288 个采样种子交叉核对，重叠均为零。[独立性记录](../raw/independence.json) 仅覆盖能查到的历史清单。该检查不能说明训练集之外的所有现实晶体均未见过。

标准条件为每块 8 个组成、6 个 B3 通道、9301 权重。4、8、16 个组成使用同一个面板前缀，每四个位置包含一项二元、两项三元、一项四元。低并发仅调整 B3 通道和相应核集合。权重迁移仅改为 9302、9303，条件、输入顺序和采样种子保持相同。6 通道用 0/2/4/6/8/10，3 通道用 0/2/4，D4 在 10，P0 和 ALIGNN 在 12/14，GPU 驱动进程在 16。低并发下 D4 不再和 B3 共用核 10，解释时包含这种资源关系变化。

每个面板每档只执行一遍五臂配对，未挑最快重复。共 18 个块、90 次串行冷启动、每方法 156 个组成次。独立面板只有 3 个，同一面板的不同工作负载共享组成及种子。面板差异同时包含组成和种子变化，不能单独估计种子方差。所有结论只针对本机 RTX 4090 和当前 CPU、库版本、进程边界。重放核验与 4090 生成严格分开。

## 原始总量与核验

|方法|提议|计费槽 / 实进 B3|合理 CIF|合理唯一|满三组成次|形成能 / 带隙 / 联合唯一|总秒|份/分|
|---|---:|---:|---:|---:|---:|---:|---:|---:|''']
 for n,v in o['arms'].items():
  out.append(f"|{name[n]}|{v['proposals']}|{s[n]['slots']} / {s[n]['reached']}|{v['valid']}|{v['unique']}|{v['full']}|{v['eform']} / {v['gap']} / {v['joint']}|{v['seconds']:.3f}|{v['rate']:.2f}|")
 h=s['auto'];cross=data['cross_load_differences']
 out+=[f"""
共 4,212 条提议和 2,340 个计费槽。所有同预算臂的六条提议关键字段、所选队列、求解摘要、记录的 CIF 散列和实际文件散列、代理值、距离、E3 与 D4 选择对比中，差异为零。每个六候选方法有 {h['traces']} 个槽包含已记录轨迹，共 {h['scalar']:,} 次物理标量评价，核对 {h['cif_files']} 份实际 CIF 文件。所有方法共记录 {sum(x['guard_count'] for x in o['arms'].values())} 次高内存保护触发。名义槽与实进 B3 差额为入口判退，不重新抽取。合理性及命中按冻结代理评价，未做外部 DFT 认证。

标准权重下，比较每个面板标准 8 和 small、large、cpu3 的公共位置，共 60 对。六候选提议差异 {cross['proposals']} 对，所选队列差异 {cross['queue']} 对，最终输出差异 {cross['delivery']} 对。跨权重只保证同输入和同随机带，不要求生成结果相等。

## 完整吞吐的配对效果

下表用总交付数除以总时间。单块范围来自未舍入值。整体数字按这套实验计划的 156 个组成次加权，不等于实际线上负载分布。

|I11 相对|合并增幅|单块中位|单块范围|更快|过 10%|每块节时中位秒|三面板重采样范围|
|---|---:|---:|---:|---:|---:|---:|---:|"""]
 for n,v in o['effects'].items():
  lo,hi=data['range27'][n]
  out.append(f"|{name[n]}|{v['gain']:+.2f}%|{v['median']:+.2f}%|{v['lo']:+.2f}% 至 {v['hi']:+.2f}%|{v['better']}/18|{v['over10']}/18|{v['median_s']:+.3f}|{lo:+.2f}% 至 {hi:+.2f}%|")
 out+=[f"""
对三个完整面板有放回取三次，枚举 27 种有序组合，保留面板内所有配对。报告全范围作为样本敏感性检查，不将其解释为具有稳定覆盖率的 95% 置信区间。另有 [逐面板剔除结果](../raw/drop_one_panel.csv)。按历史标准逐块核对，速度过线 {o['effects']['fixed']['over10']}/18，四项质量护栏 {o['quality']}/18，两者同时通过 {o['both']}/18。该计数为迁移诊断，未替代原正式两轮验收。

## 逐负载和逐块结果

每档各含 A、B、C 三个配对，单项增幅均为 I11 相对列标题方法的吞吐变化。

|工作负载|固定 / I11 交付|相对固定|相对原六|相对直接子网|相对通用优化|速度与质量均过|
|---|---:|---:|---:|---:|---:|---:|"""]
 for k,l in labels.items():
  v=z[k];p=v['arms']
  out.append(f"|{l}|{p['fixed']['unique']} / {p['auto']['unique']}|"+'|'.join(f"{w['gain']:+.2f}%" for w in v['effects'].values())+f"|{v['both']}/3|")
 out+=['''
下表每一行的前两项为合理唯一份数，后四项为 I11 相对各基线的吞吐变化。质量列只列出相对固定版下降的字段与差额。所有百分比由未舍入秒数计算。

|块|固定 / 六候选|对固定|对原六|对直接子网|对通用优化|固定速度线|质量|
|---|---:|---:|---:|---:|---:|---|---|''']
 for k in labels:
  for c in 'abc':
   r=pairs[c+'-'+k]
   q='、'.join(l+r[f+'_delta'] for f,l in zip(('valid','eform','gap','joint'),('合理','形成能','带隙','联合唯一')) if int(r[f+'_delta'])<0) or '通过'
   out.append(f"|{r['block']}|{r['fixed_U']} / {r['auto_U']}|"+'|'.join(f"{float(r[n+'_gain']):+.2f}%" for n in list(name)[:-1])+'|'+('通过' if r['speed']=='True' else '未过')+'|'+q+'|')
 out+=['''
## 末槽约束与剩余空间

设 b 是 I11 中所有发生 D4 交付的池里最晚的槽返回时刻，T 是同一次实测完整时间。固定其他条件，假设该时刻之后的开销全部消失，最快也只能降到 b。严格超过主基线 10% 要求 T 小于 U×T固定/(1.1×U固定)。所以若允许时间减 b 仍非正，仅减少末槽后的工作不够。这里保持观测到的槽返回时刻及产出不变，任何改变资源争用、上游时序或候选的算法都可能改变这个条件界。

下表每格为三个独立面板的均值，单位秒。末槽提前量和尾部缩短量是相对原六候选的配对差，合计为完整节时。分解只描述时间落在何处，不能把较早返回全部归因于 B3 内核。

|负载|I11 全程|I11 末槽|末槽后剩余|原六等 D4 就绪|I11 等 D4 就绪|末槽提前|尾部缩短|仅消除尾部仍不过|
|---|---:|---:|---:|---:|---:|---:|---:|---:|''']
 for r in rows('limits_by_load.csv'):
  out.append('|'+labels[r['profile']]+'|'+'|'.join(f"{float(r[f]):.3f}" for f in ('T_auto','B_auto','tail','wait_six','wait_auto','b3_end_advance','tail_reduction'))+'|'+r['need_earlier']+'/3|')
 out+=['''
仅列速度未过的配对。余量为允许时间减当前时间，正值才过线。

|块|允许上界秒|实际秒|末槽秒|当前余量秒|尾部清零余量秒|
|---|---:|---:|---:|---:|---:|''']
 for k in sorted(limits):
  r=limits[k]
  if float(r['margin'])<=0:
   out.append('|'+k+'|'+'|'.join(f"{float(r[f]):.4f}" for f in ('T_max','T_auto','B_auto','margin','margin_if_zero_tail'))+'|')
 out+=['''
[逐臂时间](../raw/timing.csv) · [逐块对照](../raw/pairs.csv) · [逐组成](../raw/per_target.csv) · [逐槽](../raw/slots.csv) · [完整执行事件](../raw/events.csv) · [时间上界](../raw/conditional_limits.csv) · [独立复算](../raw/independent_check.json) · [汇总](../raw/transfer.json) · [实测复核](W48E_Review_and_Decision.md)''']
 (R/'W48D_Transfer.md').write_text('\n'.join(out)+'\n')
if __name__=='__main__':main()
