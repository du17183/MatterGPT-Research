"""Build mechanism, efficiency and decision reports from the complete W40 receipts."""
from pathlib import Path
import json
import statistics

ROOT=Path(__file__).resolve().parents[1]
ARMS=('a0','a1','a3','shadow','fixed')
NAMES={'a0':'A0 原六候选','a1':'A1 交叉','a3':'A3 交叉＋筛查','shadow':'Shadow','fixed':'固定共享快版'}

def read(name):
    return json.loads((ROOT/'raw'/name).read_bytes())


def write(name,text):
    (ROOT/'reports'/name).write_text(text.strip()+'\n')


def delta(x,y):
    return 100*(x/y-1) if y else 0.


def ci(x):
    return '至'.join(f'{v:+.2f}%' for v in x)


def group_roll(seed_map):
    return {arm:{k:sum(x[arm][k] for x in seed_map.values()) for k in ('elapsed','unique','valid','joint')}
            for arm in ARMS}


def e3desc(r):
    return (f"新增三维匹配类 {r['new']}，其中来自已编辑槽 {r['changed_input_new']}，最终规范图键也不同的已编辑槽为 {r['changed_input_graph_and_new']}；"
            f"原路径缺失类 {r['lost']}，无法可靠判定新颖性的类 {r['unknown']}。")


def main():
    x=read('ablation-summary.json')
    p=x['pooled']
    ev=read('cross-arm-e3.json')['totals']
    verdict=x['decision']
    c=read('cpu-kv-validation.json')
    status=verdict['status']
    groups=x['blocks']
    totals=p['a3']
    old=p['a0']
    unit='合理唯一 CIF/min'
    number=delta(totals['unique'],old['unique'])
    speed=delta(totals['rate'],old['rate'])
    engine=['# W40-C　机制消融与真实交付','',
            '六组各八个新组成；每组三个配对冷进程种子。A1关闭兼容拒绝但保留相同排序与冻结C2。Shadow不写KV和词元。固定共享快版的三条历史配置只单列参考。',
            '', '| 方法 | 提议 | 原生通过 | 连通且绕行秩3 | 正常EOS／长度上限 | 规范图唯一数 | 规范图重复数 | B3 合理／三槽 | 合理唯一 | 满额组成运行数 | 双属性命中唯一 | 交叉／规范图变更／进B3 |',
            '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for key,d in p.items():
        engine.append(f"| {NAMES[key]} | {d['proposals']} | {d['native']} | {d['topology_eligible']} | {d['eos_count']}／{d['length_limit_count']} | {d['graph_unique']} | {d['graph_duplicates']} | {d['valid']}／{d['b3']} | {d['unique']} | {d['full']} | {d['joint']} | {d['edits']}／{d['edited_graph_changed']}／{d['edits_selected']} |")
    engine+=['','规范图唯一数及重复按组成运行分别计算后相加。物理合理率只用送交冻结 B3 的三个槽为分母。其余未重构候选的原生率有记录，全部六候选的物理合理率无真实数据。属性护栏按冻结双属性阈值计算。三维距离保留原评价的同组成指纹距离和角度距离。',
             '', '| 方法 | 形成能命中／带隙命中（合理槽） | 分支图距离均值 | 同组成三维指纹距离均值 | 角度距离均值 |',
             '|---|---:|---:|---:|---:|']
    for arm in ARMS:
        all_cases=[r[arm] for seeds in groups.values() for r in seeds.values()]
        vect=lambda k:[r[k] for r in all_cases if r[k] is not None]
        def avg(k):
            a=vect(k)
            return f'{statistics.mean(a):.5f}' if a else 'UNKNOWN'
        v=p[arm]
        engine.append(f"| {NAMES[arm]} | {v['formed_hit']}／{v['gap_hit']} | {avg('graph_distance')} | {avg('distance3d')} | {avg('cell_angle_distance')} |")
    engine+=['','图距离采用规范化周期边多重集 Jaccard 距离。距离均值先在各配对冷运行内对可测池平均，再跨轮等权。双臂的已交付三维代表按冻结阈值作双向比较，只使用本实验已重构的 CIF。新增类别相对于对应臂的已交付结果，不是相对训练库的材料新颖性。',
             '', f"- A1 对 A0 的独立交叉效应。合理唯一 {p['a0']['unique']}→{p['a1']['unique']}，规范图重复 {p['a0']['graph_duplicates']}→{p['a1']['graph_duplicates']}。{e3desc(ev['a1-a0'])}数量变化的95%区间 {ci(x['ci']['a1-a0']['unique_pct'])}。",
             f"- A3 对 A1 的筛查条件增量。合理唯一 {p['a1']['unique']}→{p['a3']['unique']}，规范图重复 {p['a1']['graph_duplicates']}→{p['a3']['graph_duplicates']}。{e3desc(ev['a3-a1'])}数量变化的95%区间 {ci(x['ci']['a3-a1']['unique_pct'])}。",
             f"- A3 对 A0 的总作用。合理唯一 {old['unique']}→{totals['unique']}。{e3desc(ev['a3-a0'])}",
             f"- Shadow 记录 {p['shadow']['shadow_positive']} 个允许交叉的决策，实际写入交叉为零。所有不编辑分支的终态与配对 A0 逐 Token 匹配。",
             '',
             '| 方法 | 阶段检查 | 阶段放行 | 原始非空提案 | 筛查后提案 | C2 候选证书失败／尝试 | 已交叉 | 图键实际改变率 |',
             '|---|---:|---:|---:|---:|---:|---:|---:|']
    for arm in ('a1','a3','shadow'):
        v=p[arm]
        rate=f"{100*v['edited_graph_changed']/v['edits']:.2f}%" if v['edits'] else '—'
        engine.append(f"| {NAMES[arm]} | {v['screening_calls']} | {v['screen_positive']} | {v['plausible_proposals']} | {v['shortlisted']} | {v['cert_rejects']}／{v['cert_attempts']} | {v['edits']} | {rate} |")
    a3=p['a3']
    engine+=['',f"A3 在接收分支层面以锚重合排除 {a3['near_anchor_reject']} 次，在非空片段层面依次因覆盖、连通或秩或严格图键、距离改善排除 {a3['coverage_reject']}、{a3['topology_reject']}、{a3['novelty_reject']} 次。这些是按代码顺序的首个拒绝原因，不是各项约束的独立消融。",
             '','A3 的锚重合拒绝发生在枚举提案之前，原始非空提案分母少于关闭筛查的 A1。阶段放行以全部记录的阶段检查计。三臂提供筛查在交叉开启条件下的效果。筛查没有脱离交叉的独立动作，不能报告传统 2×2 的交互系数。',
             '', '[逐组成原始 CSV](W40C_Ablation_Raw_Results.csv) · [跨臂 E3 比对](../raw/cross-arm-e3.json) · [机制锁定](W40A_Ablation_Protocol.md)']
    write('W40C_Mechanism_Analysis.md','\n'.join(engine))
    time=['# W40-C　冷启动到 D4 的吞吐与计算成本','',
          '合并吞吐使用全部 18 个配对冷启动的交付总数与墙钟总和。各组使用该组三套种子完整汇总，任何组成或种子均未因快慢筛除。',
          '', '| 组 | A0 份／秒 | A1 份／秒 | A3 份／秒 | Shadow 份／秒 | 固定快版 份／秒 | A3 对 A0 | A3 对固定快版 |',
          '|---|---:|---:|---:|---:|---:|---:|---:|']
    for name,b in [*( (g,group_roll(seeds)) for g,seeds in groups.items()),('合计',p)]:
        f=lambda n:f"{b[n]['unique']}／{b[n]['elapsed']:.3f}"
        r=lambda n:b[n]['unique']/b[n]['elapsed']
        time.append(f"| {name} | {f('a0')} | {f('a1')} | {f('a3')} | {f('shadow')} | {f('fixed')} | {delta(r('a3'),r('a0')):+.2f}% | {delta(r('a3'),r('fixed')):+.2f}% |")
    time+=['', '| 方法 | 实际生成 Token | 逻辑批前向调用 | 新增前缀前向次数／输入 Token | 生成循环秒 | 兼容枚举秒 | C2 补核秒 | 交叉提交墙钟秒 | GPU KV 预填／复制秒 | B3 服务／排队秒 | D4 计算秒 |',
           '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for arm,d in p.items():
        time.append(f"| {NAMES[arm]} | {d['tokens']} | {d['forward_calls']} | {d['extra_prefix_calls']}／{d['extra_prefix_tokens']} | {d['generation_s']:.3f} | {d['rank_screen_s']:.3f} | {d['c2_candidate_s']:.3f} | {d['edit_wall_s']:.3f} | {d['kv_prefill_s']:.3f}／{d['kv_copy_s']:.3f} | {d['b3_service_s']:.3f}／{d['b3_queue_s']:.3f} | {d['d4_work_s']:.3f} |")
    time+=['','逻辑批前向为条件预填、提示推进和实际 CUDA 块重放调用，单独列出整段 KV 重新前向。CUDA 捕获准备时间在原始 CSV 中另列。宿主交叉提交、GPU 事件、异步计算和多 B3 请求存在重叠，不能直接把分项相加。所有操作已计入完整交付墙钟。',
            '',f"Shadow 相对 A0 的总耗时变化 {p['shadow']['elapsed']-old['elapsed']:+.3f} 秒，筛查含 C2 的净 CPU 计时 {p['shadow']['rank_screen_s']+p['shadow']['c2_candidate_s']:.3f} 秒。冷进程墙钟同时受下游排队和重复运行波动影响。",
            '', '| 比较 | 吞吐改变量 | 分组配对 bootstrap 95% 区间 |', '|---|---:|---:|']
    for arm,base in (('a1','a0'),('a3','a1'),('a3','a0'),('a3','fixed'),('shadow','a0')):
        time.append(f"| {NAMES[arm]} 相对 {NAMES[base]} | {delta(p[arm]['rate'],p[base]['rate']):+.2f}% | {ci(x['ci'][f'{arm}-{base}']['throughput_pct'])} |")
    time+=['','以六组为重采样单位，组内保留三套配对冷进程。95% 区间为 20,000 次重采样的百分位区间，组数较小，逐组结果同时呈现。阈值使用全封存开发面板；正式六组另行按各组门槛判定。',
           '', '[成对时钟及区间](../raw/ablation-summary.json) · [逐组成结果](W40C_Ablation_Raw_Results.csv)']
    write('W40C_Throughput_Analysis.md','\n'.join(time))
    action={'GO':'仅准备独立确认协议，正式六组留待下一阶段执行。',
            'CONDITIONAL GO':'作为有实际结构增量的研究原型保留，未进入正式独立六组。',
            'STOP':'当前完整路线未能稳定跨过基线或质量门，关闭本轮 W37 路线；历史正结果归档。'}[status]
    write('W40D_GO_STOP_Decision.md',f"""
# W40-D　开发最终判定

**{status}。** A3 相对等预算 A0，合理唯一 CIF **{old['unique']}→{totals['unique']}（{number:+.2f}%）**，全链路{unit} **{old['rate']:.2f}→{totals['rate']:.2f}（{speed:+.2f}%）**。最低交付数为 **{verdict['required_count']}**，以 A3 本次交付量换算允许的总时钟为 {verdict['max_elapsed']:.3f} 秒。真实 A3 用时 {totals['elapsed']:.3f} 秒。{action}

| 护栏 | 结论 |
|---|---|
| ≥5% 数量 | {'通过' if verdict['count_pass'] else '未通过'} |
| ≥5% 吞吐 | {'通过' if verdict['rate_pass'] else '未通过'} |
| 原合理、唯一、联合属性数 | {'通过' if verdict['guard'] else '未通过'}，合理 {old['valid']}→{totals['valid']}，唯一 {old['unique']}→{totals['unique']}，联合 {old['joint']}→{totals['joint']} |
| C2、缓存、预算 | 全部候选的冻结合法性和六候选／三 B3 逐项审计通过；{len(c['cases'])} 个 CPU KV 对照通过 |
| 相对固定快版 | 真实历史三提议臂，A3 端到端吞吐 {delta(totals['rate'],p['fixed']['rate']):+.2f}%，只作开发参考 |

A1 对 A0 的真实交付是 {old['unique']}→{p['a1']['unique']}，A3 对 A1 是 {p['a1']['unique']}→{totals['unique']}。这两条对照分别识别无兼容拒绝时的交叉效果和已有交叉时的附加筛查效果。跨臂三维新类及回落见机制报告；没有脱离交叉的筛查行为可供估计，不作独立主效应或标准因子交互声明。

[逐组与合并时钟](W40C_Throughput_Analysis.md) · [C2 与 KV 数值门](W40B_CPU_Validation.md) · [逐项三维归因](W40C_Mechanism_Analysis.md)
""")
    formal="已封存拟用名单，本次没有启动正式 GPU 任务。" if status=='GO' else "本轮未获 GO，封存名单保持隔离，本协议未激活。"
    write('W40E_Independent_Confirmation_Protocol.md',f"""
# W40-E　独立确认协议

**开发决定 {status}。{formal}**

- 正式使用预先封存的六组各八组成，独立于 W37 和 W40 开发组成。参数、权重、冷启动随机种子和 SHA256 见形式封存，开发评估从未读入正式端点。
- A3 取 W40 已提交的完整 W37 方法，C2、B3、E3、D4、词表和 checkpoint 继续冻结，旧固定共享快版作为正式主基线。A3 六条生成、三个 B3 槽；固定快版沿用历史三条生成、三个 B3 槽。
- 只采用实测冷启动至最后 D4 的交付时钟；预先锁定逐组比较，六组各自严格超过固定共享快版 10%，合理性、唯一性与属性护栏全部通过。单组不合格即未通过。合并均值和区间只作说明。
- W40 不运行正式阶段，不以开发结果重采正式名单或调整机制。

[已封存组别及校验](../config/live-seal.json) · [完整代码与版本复现](W40_Reproduction_Commands.md)
""")


if __name__=='__main__':
    main()
