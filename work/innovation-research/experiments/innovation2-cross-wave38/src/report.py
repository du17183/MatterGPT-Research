"""Publish the deduplicated literature and CPU decisions."""
from collections import Counter
import csv
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def read(path):
    return json.loads(path.read_bytes())


def main():
    with (ROOT/'config/mechanisms.tsv').open() as f:
        data=list(csv.DictReader(f,delimiter='\t'))
    assert len(data)==len({r['mechanism'] for r in data})==50
    assert all(r['source'].startswith('https://') for r in data)
    state={'CPU':'冻结模型 CPU 实测','EXTERNAL':'文献和本地准入筛查','TRAIN':'需训练，未放行'}
    lines=['# 第 38 轮独立算法机制台账','','| 编号 | 方向 | 机制与迁移 | 判定依据 | 验证级别 | 原始出处 |','|---|---|---|---|---|---|']
    for d in data:
        lines.append(f"| {d['id']} | {d['family']} | **{d['mechanism']}**。{d['transfer']} | {d['falsification']} | {state[d['status']]} | [{d['paper']}]({d['source']}) |")
    (ROOT/'reports/Mechanism_Screen.md').write_text('\n'.join(lines)+'\n')
    t=read(ROOT/'raw/steering-full-screen.json')['totals']
    r=read(ROOT/'raw/ratio-screen.json')['totals']
    status=Counter(d['status'] for d in data)
    report=f"""# 第 38 轮开发筛查

本轮按 50 个独立机制核对原始研究及项目约束。{status['EXTERNAL']} 项止于文献和证据准入，{status['TRAIN']} 项缺少训练准入，{status['CPU']} 项在冻结模型和旧组成上执行真实 CPU 概率回放。第 37 轮多边交叉、不达标的随机流耦合、单步概率改写、注意力遮蔽和已被排除的无放回补采均未重新计数。 [逐项筛查](Mechanism_Screen.md) · [旧路线登记](../../innovation2-cross-wave37/reports/Exclusion_Ledger.md)

- **残差引导**使用已见图中端点欠覆盖的信息生成一个冻结嵌入方向。在 {t['tests']} 个位置的原 C2／Top-p 对照中出现 {t['mismatch']} 次原动作不一致。{t['changed_pools']} 个组成能确证首次分叉，只有 {t['shortage_changed']} 个属于旧候选低产出组。即使这些组成补满，缺额增量仅 {t['conditional_quantity']} 份，低于 161 份开发基线要求的 9 份。之后的候选结构和B3终态未知。 [CPU 原始统计](../raw/steering-full-screen.json) · [激活引导先例](https://arxiv.org/abs/2308.10248)
- **似然比前缀交换**为独立的整段接受机制。用冻结模型在真实C2合法支撑下比较原始与交换后前缀的似然，将图差异作为整段代价。{r['tries']} 次测试只有 {r['accepts']} 个交换被接受，触及旧缺额 {r['ceiling_gain']} 份。本实验的自适应触发按生成状态选择，因此没有主张整个过程具有全局Metropolis平稳分布。 [CPU 原始统计](../raw/ratio-screen.json) · [Metropolis 原始论文](https://doi.org/10.1063/1.1699114)

**本轮无 GPU 放行项。** 冻结模型、C2、B3、E3、D4 与论文发布版本均只读。没有将 CPU 的冻结旧路径替换结果当作实际生成端点。
"""
    (ROOT/'reports/Decision.md').write_text(report)
    print(status)


if __name__=='__main__':
    main()
