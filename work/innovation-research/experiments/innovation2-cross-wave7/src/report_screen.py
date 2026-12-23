"""Render the 50 reproducible trigger rules and their historical evidence."""
from pathlib import Path
from prefix_policy import ROOT, SIGNATURES, SELECTORS, PROBE
import json

NAMES={
 'ordered':'有序自由词元', 'indexed_edges':'有编号无序边及周期位移', 'periodic':'轴变换与平移规范周期键',
 'type_voltage':'元素对与位移维数', 'quotient_wl':'带颜色商图的两轮邻域聚合',
 'components_rank':'连通分量数、绕行秩与覆盖度', 'recent_edges':'最近三条完整边',
 'degree_profile':'元素类型分层的顶点度', 'endpoint_order':'有序边端点', 'class_counts':'元素对边计数',
 'anchor_scarcity':'前三槽缺类时改后三槽', 'no_marginal_class':'后三槽无新增类时整组改',
 'class_reservation':'保护每个前缀类的首槽', 'anchor_collision':'只替换撞前三槽的候选',
 'single_redundant':'最多替换最后一个冗余槽'
}
raw=json.loads((ROOT/'raw/prefix-screen.json').read_bytes())
out=['# 第七轮50项　原子声明置换的因果触发','',
     f'在相同的前 {PROBE} 个自由词元时点，从原序六条分支提取十种信号，分别应用五种触发或保护策略。每种规则在旧 24 个开发组成上实算。完整旧实验只有全保留或所有可置换槽都置换两种覆盖，因此混合臂的合理唯一交付不从历史拼出。','',
     '| 编号 | 信号 | 策略 | 拟改变的槽 | 混合情景池数 | 有真实配对支持的累计净增 | B组原第5槽保留 |',
     '| --- | --- | --- | ---: | ---: | ---: | --- |']
number=0
for a in SIGNATURES:
    for b in SELECTORS:
        number+=1
        r=raw['policies'][f'{a}|{b}']
        out.append(f"| T{number:02d} | {NAMES[a]} | {NAMES[b]} | {r['switch_lanes']} | {r['mixed_pools']} | {r.get('exact_gain_on_whole_arm_pools',0):+d} | {'是' if r['avoids_B_loss'] else '否'} |")
out.extend(['',
 '旧开发 B 组的 JVASP-79050 在原六候选臂送入第 1、2、5 槽，交付三个合理唯一 CIF。置换臂送入第 1、2、4 槽，第三个提交的 CIF 与第一个合并，交付两个。两臂前三原始序列和保留下来的两个 CIF 字节完全一致。见编号为 0 的程序索引时，原始槽为 0、1、4，对照置换槽为 0、1、3。',
 '',
 '选择商图门控和精确分支保护分别代表两种计算点。前者在旧开发资料按同池整臂规则回放为 56→59，后者在包含 B 失效案例时保留原始第 5 槽，但混合槽的物理收益仍需实测。两者与固定共享快版及原六候选等预算对照在新数据上比较。旧实绩与正式数据分离。 [CPU 原始筛查](../raw/prefix-screen.json) · [封存协议](../config/protocol.md) · [前轮实验](../../innovation2-cross-wave4/reports/Orbit_Evidence.md)',''])
assert number==50
(ROOT/'reports/Search_50.md').write_text('\n'.join(out))
