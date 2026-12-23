"""Write paired end-to-end and ablation summaries."""
from tables import *
assert len(rows('formal'))==6 and len(rows('dev'))==4
formal=u['formal'];dev=u['dev']
fs=formal['sums'];flags=formal['per_block']
def cnt(k):return sum(x[k] for x in flags.values())
def ok(k):return '通过' if k else '未通过'
def bad(k):return '、'.join(label(z) for z,f in flags.items() if not f[k]) or '无'
def save_report(name,s):(F/name).write_text(s)
def text_phase(phase):
 m=u[phase]
 return f"""
## {'正式六组' if phase=='formal' else '开发配对'}

{byphase(phase)}
每格为交付份数 / 冷启动至最后 D4 的秒数 / 合理唯一 CIF 每分钟。
{contrast(phase)}
### 逐层消融

节约秒数为对照总用时减试验总用时。合并吞吐按总交付除以总时长，逐块胜负按每块完整吞吐计算。
{effect(phase)}
### 交付数量与墙钟时间

相对固定共享快版的吞吐比为交付比乘以基线时间与新时间之比。两项百分比不可相加。对原六候选的省时则按最后一个 B3 槽结束切成两段，段内仍有并行重叠，不能把整段归给某个算子。
{contributions(phase)}
### 阶段时间

从冷启动起算的平均秒数，末列为最后一个 B3 槽完成到最后 D4 交付的差。首批与末批生成取生成器 measurements 的 end，包含流水线启动以来的已耗时间。P0 和 ALIGNN 按各池 evaluation_runtime 的服务回执完成时刻，未扣排队。时段有重叠，不做简单累加。
{timings(phase)}
### 一致性和资源核对

每个组成记三个槽，若原生入口判退仍占槽，不做补采样。有 B3 回执的槽与有数值轨迹的阶段分别计数。落盘 CIF 包括未通过物理护栏的终态。内存列为几何工作进程回执中的最高 RSS，不含其他进程、GPU 或操作系统缓存。
{safety(phase)}
"""
save_report('Ablation.md',"""# 自动选择的净增量

自动、普通、原 I11 和无裁剪底座四臂均复用 D4 预加载和 P0 目标专用计算。原六候选使用相同解码与筛选规则。固定共享快版沿用原三候选。所有臂均安装相同的局部邻居保护。详见 [选择器和对照定义](Auto_Selection.md)。

## 正式配对不确定性
"""+intervals()+"""
每组完整的六臂运行组成一个配对单位，穷举 6⁶ = 46,656 个有放回重抽样序列，对每次的合并吞吐比取 2.5% 和 97.5% 分位数。该区间描述六块间波动，样本小且每块单次测量，不能识别同一组成集内的重复计时方差，未做多重比较校正。开发集两个组成块各用两个种子，不当成四组独立样本计算区间。

"""+text_phase('formal')+text_phase('dev')+"""
## 复核字段

逐条比对每组同种子的提议文本、条件、请求种子、重构种子、随机带摘要、终止状态、原生解析、Token 和前向计数、选中索引、B3 队列。对照求解轨迹摘要、物理标量评价次数、落盘 CIF 字节摘要、有效性、结构哈希、P0、形成能、带隙、E3、结构距离和 D4 选中序号。固定共享快版只对齐六候选中最初三条，允许路由与最终结果不同。使用原生 B3，未另启严格预算试验。生成器由同一未改动脚本运行，本轮未导出逐层 KV 张量。

原始表见 [时序](../raw/timing.csv)、[逐组成结果](../raw/per_target.csv)、[逐槽结果](../raw/slots.csv)、[不一致字段](../raw/differences.json) 及 [门槛判定](../raw/summary.json)。
""")
save_report('Formal_Six.md',f"""# 正式六组验收

相对固定共享快版严格超过 10% 的组数为 **{cnt('speed')}/6**，质量护栏通过 **{cnt('quality')}/6**。对应原六候选超过 10% 的组数为 {cnt('same_budget')}/6。主基线仍为固定共享快版。{'六组均达到速度和质量要求。' if cnt('speed')==6 and cnt('quality')==6 else '未过吞吐的组为 '+bad('speed')+'。未过质量的组为 '+bad('quality')+'。'}
{gates()}
时间余量为自动版实际交付量 × 固定版耗时 / (1.10 × 固定版交付量) − 自动版耗时。正值才能过线，负值绝对值表示以当前交付量到达边界还需节约的秒数。所有判定采用未舍入数值。每个计时段始于冻结流水线 runtime.start，止于最后 D4 的 delivered。不计交付后的进程清理。没有使用 shell 耗时代替基线口径。

## 冻结质量护栏

依次为固定版与自动版的数量，每组 24 槽，形成能及带隙取有效行内命中数，联合命中按 E3 类去重。质量门槛按原规则逐组检查合理、形成能、带隙、联合唯一四项均不降。合理唯一和满额组成另列。
{guards()}
## 封存条件

每组 8 个不同组成，二元、三元、四元组成为 2、4、2。主试验按开发前的 [协议](../config/protocol.json) 执行。六个正式种子是各 roster 的第一个种子，池内按索引递增。六种方法的先后顺序按组轮换，每臂在六个位置各出现一次。每臂每组各一次，未补跑、未换种、未更改正式主方法。
"""+table(['组','初始种子','执行顺序'],[[label(t['block']+':0'),t['seed'],' → '.join(t['order'])] for t in P['order'] if t['block'].startswith('formal')])+"""
运行卡为 RTX 4090，主机绑定 0,2,4,6,8,10,12,14,16，6 个 B3 工作进程。单臂 180 秒超时。仅开发 B 第二种子的原 I11 运行遇到上级调度会话中止，子进程按时完成并保留原始 runtime、24 个槽和 D4 回执，未重启该臂。该事件不能归因于内存或算法。
""")
print('speed',cnt('speed'),'quality',cnt('quality'),'formal',formal['gates'])
