from collections import Counter
from csv import DictReader
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def read(f):
    return json.loads(f.read_bytes())


def main():
    with (ROOT/'config/mechanisms.tsv').open() as f:
        records=list(DictReader(f,delimiter='\t'))
    assert len(records)==len({d['mechanism'] for d in records})==50
    assert all(d['source'].startswith('https://') and d['falsification'] for d in records)
    labels={'CPU_GPU':'CPU 后上 4090','EXTERNAL':'文献和本地证据准入','TRAIN':'需训练，未放行'}
    entries=['# 第 39 轮独立算法机制台账','',
             '| 编号 | 方向 | 机制与迁移 | 判定条件 | 验证深度 | 原始出处 |','|---|---|---|---|---|---|']
    for d in records:
        entries.append(f"| {d['id']} | {d['family']} | **{d['mechanism']}**。{d['transfer']} | {d['falsification']} | {labels[d['status']]} | [{d['paper']}]({d['source']}) |")
    (ROOT/'reports/Mechanism_Screen.md').write_text('\n'.join(entries)+'\n')
    groups=read(ROOT/'raw/audit-dev.json')
    counts=read(ROOT/'raw/canonical-audit.json')['dev']
    filter_stats=read(ROOT/'raw/switch-screen.json')['totals']
    stat=Counter(d['status'] for d in records)
    lines=['# 第 39 轮筛查与 RTX 4090 验证','',
        f"50 项独立机制中，{stat['EXTERNAL']} 项停在文献／本地证据准入，{stat['TRAIN']} 项需要训练，1 项在冻结模型 CPU 回放后进入 RTX 4090。已停止的图改写、随机流耦合和单步重权未作为第39轮新机制。 [候选台账](Mechanism_Screen.md) · [上一轮](../../innovation2-cross-wave38/reports/Decision.md)",
        '',
        f"从旧 Q01 的 64 个组成复算迁移位置和候选动作。{filter_stats['matches']} 个原动作复现、{filter_stats['mismatches']} 个不一致；可证切换会使 {filter_stats['changed']} 个组成分叉。仅在发生分叉的低产出组成中填满旧候选缺额的乐观情景可增加 {filter_stats['ceiling_gain']} 份，足以开展一次独立开发验证。正式模型选择只用活候选的周期图重合，未读取旧B3或3D标签。 [CPU证据](../raw/switch-screen.json) · [模型选择先例](https://arxiv.org/abs/2406.18665)",
        '', '| 组 | 固定共享快版 | 原六候选 | 冻结检查点迁移 | 相对原六候选吞吐 | 相对固定共享快版吞吐 |','|---|---:|---:|---:|---:|---:|']
    q=groups['pooled']
    for key,r in [*groups['blocks'].items(),('合计',{'arms':q})]:
        arm=r['arms']
        f=lambda n:f"{arm[n]['unique']} 份／{arm[n]['seconds']:.3f} 秒"
        diff=lambda n:100*(arm['switch']['rate']/arm[n]['rate']-1)
        lines.append(f"| {key} | {f('fixed')} | {f('six')} | {f('switch')} | {diff('six'):+.2f}% | {diff('fixed'):+.2f}% |")
    repeats=lambda n:sum(v[n]['canonical_duplicate_rows'] for v in counts.values())
    check=lambda n:sum(a['checks'].get(n,0) for a in groups['blocks'].values())
    gate=groups['gate']
    lines+=['', f"24 个新组成上，{check('changed')} 条候选真正改变，其中 {check('in_b3')} 条进入三个冻结槽。规范化周期图重复数由 {repeats('six')} 变为 {repeats('switch')}。联合属性命中 {q['six']['joint']}→{q['switch']['joint']}。",
            f"生成子批分别执行使 CUDA 图块重放从 {check('launches_base')} 次增至 {check('launches_new')} 次，实测整轮从冷启动到 D4 多用 {q['switch']['seconds']-q['six']['seconds']:.3f} 秒。单次配对不能把全部时间差归因给第二权重或图重放。",
            '',f"**开发判定 {'GO' if gate['pass_development'] else 'STOP'}**。开发数量和吞吐各须严格超过等预算原六候选 5%。正式六组采用固定共享快版且逐组超过 10%。",
            '','[完整 4090 统计](../raw/audit-dev.json) · [规范化图日志](../raw/canonical-audit.json) · [封存组成与种子](../config/live-seal.json) · [复现实验命令](../src/run_dev.sh)']
    (ROOT/'reports/Decision.md').write_text('\n'.join(lines)+'\n')
    print(stat)


if __name__=='__main__':
    main()
