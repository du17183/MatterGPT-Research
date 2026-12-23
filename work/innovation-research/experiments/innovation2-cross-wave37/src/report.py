from collections import Counter
import csv
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def read(path):
    return json.loads(path.read_bytes())


def main():
    with (ROOT/'config/mechanisms.tsv').open() as stream:
        records=list(csv.DictReader(stream,delimiter='\t'))
    assert len(records)==len({x['mechanism'] for x in records})==50
    assert all(x['source'].startswith('https://') and x['falsification'] for x in records)
    stats=Counter(x['status'] for x in records)
    defaults={'CPU_GPU':'CPU 后上 4090','CPU':'历史端点 CPU 筛查',
              'EXTERNAL':'文献与本地证据筛查','TRAIN':'需训练，本轮未启用'}
    lines=['# 第 37 轮独立算法机制台账','',
           '每行记录一个算法机制的迁移与可证伪条件。已停止的原实现另见历史去重，参数、窗口和种子均不单独计数。论文结果只用于迁移依据。',
           '','| 编号 | 方向 | 机制与本项目迁移 | 筛查决定依据 | 实际深度 | 原始出处 |','|---|---|---|---|---|---|']
    for d in records:
        lines.append(f"| {d['id']} | {d['family']} | **{d['mechanism']}**。{d['transfer']} | {d['falsification']} | {defaults[d['status']]} | [{d['paper']}]({d['source']}) |")
    (ROOT/'reports/Mechanism_Screen.md').write_text('\n'.join(lines)+'\n')
    a=read(ROOT/'raw/audit-dev.json')
    c=read(ROOT/'raw/canonical-audit.json')['dev']
    edges=read(ROOT/'raw/crossover-screen.json')['totals']
    model=read(ROOT/'raw/portfolio-screen.json')['totals']
    q=a['pooled']
    groups=a['blocks']
    seq=read(ROOT/'raw/sequence-screen.json')['totals']
    audit=[f'# 第 37 轮筛查和开发验收','',
           f"筛查 50 个独立机制。{stats['EXTERNAL']} 项完成原始文献与项目证据筛查，{stats['TRAIN']} 项需训练，本轮留有前置条件。双检查点组合复算 P115 的 104 个组成和三份权重；历史几何哈希近似交付 **{model['single']['geom_distinct']}→{model['dual']['geom_distinct']}**，增量不足且双加载成本未测。以无放回补采为代表的已停止路线放在排除表。Q01 中 {seq['reconstructed_duplicate_pairs']} 个三维重复对只包含 {seq['exact_and_structural_pairs']} 个文本完全相同的重复对。",
           '',f"活分支周期片段交叉在 {edges['pools']} 个旧组成的 {edges['triggered']} 个组成触发，其中 {edges['shortage_targets']} 个属于既有候选池即使使用 Oracle 仍有缺额。假设这些触发组成能全部交付，新增空间最多 {edges['new_generation_slots']} 份。该值仅用于上线筛查。",
           '', '实测用 RTX 4090 在三个开发组分别比较历史固定共享快版、原六候选、前缀片段交叉。两个六候选臂均实际只返回六条，D4 均沿固定三个 B3 槽。冷启动包含框架、原生校验、B3 和全部评价时钟。',
           '', '| 组合 | 固定共享快版 | 原六候选 | 片段交叉 | 相对原六候选吞吐 | 相对固定共享快版吞吐 |','|---|---:|---:|---:|---:|---:|']
    for k,v in [*groups.items(),('合计',{'arms':q})]:
        arms=v['arms']
        f=lambda n:f"{arms[n]['unique']} 份／{arms[n]['seconds']:.3f} 秒"
        delta=lambda n:100*(arms['splice']['rate']/arms[n]['rate']-1)
        audit.append(f"| {k} | {f('fixed')} | {f('six')} | {f('splice')} | {delta('six'):+.2f}% | {delta('fixed'):+.2f}% |")
    duplicate=lambda n:sum(r[n]['canonical_duplicate_rows'] for r in c.values())
    activated=sum(v['checks'].get('changed',0) for v in groups.values())
    in_b3=sum(v['checks'].get('in_b3',0) for v in groups.values())
    gate=a['gate']
    audit.extend(['',f"规范化周期图重复候选 **{duplicate('six')}→{duplicate('splice')}**，有 {activated} 条轨迹改动，{in_b3} 条进入实际 B3。合理且唯一的联合属性命中 {q['six']['joint']}→{q['splice']['joint']}。交付量和吞吐分别变化 {gate['quantity_pct']:+.2f}%、{gate['throughput_pct']:+.2f}%。",
                 '',f"**开发判定 {'GO' if gate['pass_development'] else 'STOP'}**。正式六组使用既有固定快版门槛，开发双项未过的运行不使用正式划分。",
                 '','[50 项文献与逐项筛查](Mechanism_Screen.md) · [旧路线排除](Exclusion_Ledger.md) · [4090 完整统计](../raw/audit-dev.json) · [CPU 机会筛查](../raw/crossover-screen.json) · [模型组合估计](../raw/portfolio-screen.json) · [周期图重复](../raw/canonical-audit.json)'])
    (ROOT/'reports/Decision.md').write_text('\n'.join(audit)+'\n')
    print(stats)


if __name__=='__main__':
    main()
