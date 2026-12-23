"""Build the paired readout without relabeling CPU stress tests as measurements."""
import json
from pathlib import Path
import sys

TITLE={
    'block': '按周期图相似度分组的多阶段随机流耦合',
    'order': '按周期图状态调整采样区间顺序',
    'bridge': '跨边内三个阶段的随机流联合排列',
}
DESIGN={
    'block': '在 32、56、80、104 个生成词元后从已发出的边计算分组。每组保留一条锚分支，其他分支共享基础随机流并按秩偏移。一次分组分配随后 24 个词元位置，下一阶段按更新后的图状态重新分组。50 项 CPU 检查由 10 种分组规则与 5 种随机流设计构成。两分支共同二分类分布的压力测试只衡量量化区间分离。',
    'order': '在相同四个检查点，根据各分支的部分周期图和同组历史，调整随后 24 个位置的端点与周期位移的 CDF 顺序。模型输出的每个词元仍有原来的概率，Top-p 和 C2 合法掩码继续在同一位置应用。50 项 CPU 检查比较 10 组图特征与 5 种自身和同伴特征权重，使用受控分类分布衡量动作分离。',
    'bridge': '根据已生成的部分图重新分组，每组保留锚分支。把其余分支随后 24 个随机数按每条边的源端点、目标端点和周期位移分成三列，只在各列内部置换已有随机数，并错开不同分支的高分位轨迹。它保持每阶段的原始随机数集合，主动改变词元间的随机依赖。50 项 CPU 检查覆盖 10 种三阶段联动方式与 5 种跨分支安排。',
}


def load(path):
    return json.loads(path.read_bytes())


def main(root, arm):
    a=load(root/'raw/audit-dev.json')
    assert len(a['blocks'])==3
    c=load(root/'raw/canonical-audit.json')['dev']
    assert len(c)==3
    batch=int(root.name.split('wave')[-1])
    cpu_file='first-departure-50.json' if batch>=35 else 'cpu-screen-50.json'
    s=load(root/'raw'/cpu_file)
    assert len(s.get('variants',s.get('policies')))==50
    f=TITLE[arm]
    design=DESIGN[arm]
    if batch==35:
        f='首个窗口提前到第 8 个自由词元后的多阶段协同'
        design='在第 8、32、56、80 个自由词元后重新编组。每组保留一条锚分支，按照已生成的周期图分组，联合调配同组其他分支接下来的 24 个随机数。50 项 CPU 检查使用真实的冻结模型分类概率，并筛选可实际改变旧前缀延续的候选规则。'
    elif batch==36:
        f='保护周期图锚分支的多阶段协同'
        design='在分段图状态相似时协调多条轨迹，同时保留由图状态或分支位置选出的锚分支。50 项 CPU 检查比较 10 种保护规则与 5 种随机流组合，确认首次分叉空间后才使用 4090。'
    rows=[f'# 第 {batch} 轮　{f}', '',design,'',
          'CPU 使用 Q01 的 64 个归档候选池与 Q07 已验证的配对标签。所有 CPU 代理结果都独立于下表的 4090 实际交付。',
          '', '4090 使用预先封存的 24 个新组成、3 组种子。每个新方法和原六候选都完成六条候选并调用三次 B3。固定共享快版按历史实际配置生成三条、调用三次 B3。计时从冷启动至该组最后一个 D4 交付。',
          '', '| 组 | 固定共享快版 | 原六候选 | 本轮方法 | 相对原六候选吞吐 | 相对固定共享快版吞吐 |',
          '|---|---:|---:|---:|---:|---:|']
    for label,v in [*a['blocks'].items(),('合计',{'arms':a['pooled']})]:
        rates=v['arms']
        st=lambda k:f"{rates[k]['unique']} 份 / {rates[k]['seconds']:.3f} s"
        changes=[100*(rates[arm]['rate']/rates[k]['rate']-1) for k in ('six','fixed')]
        rows.append(f"| {label} | {st('fixed')} | {st('six')} | {st(arm)} | {changes[0]:+.2f}% | {changes[1]:+.2f}% |")
    total=a['pooled']
    checks=[v['checks'] for v in a['blocks'].values()]
    check=lambda k:sum(v.get(k,0) for v in checks)
    canon=lambda arm,k:sum(v[arm][k] for v in c.values())
    gate=a['gate']
    rows+=['',f"合理唯一 CIF/min 为固定共享快版 {total['fixed']['rate']:.2f}、原六候选 {total['six']['rate']:.2f}、本轮方法 {total[arm]['rate']:.2f}。",
           f"相对原六候选的交付数量变化为 {gate['quantity_pct']:+.2f}%，原始合理数量 {total['six']['valid']}→{total[arm]['valid']}，合理唯一且联合属性命中 {total['six']['joint']}→{total[arm]['joint']}。",
           '',f"{check('pools_intervened')}/24 个候选池触发，{check('multi_epoch_pools')} 个池在至少两个阶段触发。{check('changed')} 条序列发生改变，其中 {check('in_b3')} 条进入 B3。模型实际生成词元 {check('generated_tokens_base')}→{check('generated_tokens_new')}，CUDA 块重放次数 {check('launches_base')}→{check('launches_new')}。",
           f"原生解析通过 {check('base_native_valid')}→{check('new_native_valid')}。Q07 的固定编号、平移规范化和符号坐标轴变换口径下，规范化周期图重复候选为 {canon('six','canonical_duplicate_rows')}→{canon(arm,'canonical_duplicate_rows')}，重复对 {canon('six','canonical_duplicate_pairs')}→{canon(arm,'canonical_duplicate_pairs')}。",
           '',f"**开发判定 {'GO' if gate['pass_development'] else 'STOP'}**。交付量与端到端吞吐均须相对等预算原六候选分别严格超过 5%，且质量护栏通过。未达门槛的轮次不使用正式持出组成。正式验收对比固定共享快版，六个组分别严格超过 10%。"]
    if arm=='block':
        rows+=['','随机流实验参考拉丁超立方取样及序贯重采样的分层思想。相似图的动态分组及连续区间分配在此实现，并使用冻结 MatterGPT 系统实测。 [McKay 等](https://doi.org/10.1080/00401706.1979.10489755) · [Gerber 等](https://arxiv.org/abs/1707.01845)']
    if arm=='order':
        rows+=['','A 组第一次新方法进程在 CUDA 检测阶段返回 PyTorch 推理张量原位更新错误。修正推理上下文后，以原组成和种子重跑；初次故障保存在技术重试目录。 [故障日志](../raw/technical-retry-01/live-dev-a-order/generation.log)']
    rows+=['',f'[CPU 50 项完整统计](../raw/{cpu_file}) · [GPU 配对与门槛](../raw/audit-dev.json) · [规范化图重复计数](../raw/canonical-audit.json) · [封存组成与种子](../config/live-seal.json) · [复现入口](../src/run_dev.sh)']
    (root/'reports/Decision.md').write_text('\n'.join(rows)+'\n')


if __name__=='__main__':
    main(Path(sys.argv[1]),sys.argv[2])
