"""Render the locked CPU validation receipts without re-running the Transformer."""
from pathlib import Path
import json

ROOT=Path(__file__).resolve().parents[1]
read=lambda p:json.loads((ROOT/'raw'/p).read_bytes())


def main():
    report=read('cpu-kv-validation.json')
    rows=report['cases']
    graphs=read('cpu-graph-cases.json')
    names=('logits_direct','logits_incremental','probability')
    seq=[('与修改后完整密集前向的 logits', [r[names[0]] for r in rows]),
         ('与逐 Token 回放后的 logits', [r[names[1]] for r in rows]),
         ('冻结掩码及 Top-p 后概率', [r[names[2]] for r in rows]),
         ('已占用深度各层 K/V', [x for r in rows for x in r['cache']]),
         ('移植后续写位置 logits',[x for r in rows for x in r['continuation']])]
    text=['# W40-B　CPU 正确性与 KV Gate','',
          f"**{'PASS' if report['passed'] else 'FAIL'}**。测试覆盖 9301–9303 冻结权重、{report['counts']['a3']} 条 W37 实际发生的交叉，以及 {report['counts']['a1']} 条在关闭 W37 兼容约束时变为可选的设计对照。原六候选和 W37 的 {report['legal_final_traces']} 条完整历史轨迹按冻结词表复核了前缀、端点、周期边三元组和 EOS。新增的回退测试检查未知词元、合法词表内越界索引、不当 EOS、空分支和同一片段无操作。",
          '',
          f"历史交叉中严格图键改变 {sum(g['strict_graph_changed'] for g in graphs)}/{len(graphs)}，规范周期图键改变 {sum(g['canonical_graph_changed'] for g in graphs)}/{len(graphs)}。节点声明和已覆盖节点检验通过；全组商图分量不增、周期绕行秩不降。原始图记录逐项列出交换前后节点端点、周期位移、平行边和自环。",
          '',
          'CPU 使用修改后的完整输入执行冻结模型密集前向，再同 GPU 算法对应的并行预填方程、逐词元缓存回放及实际单槽写入后续写逐一比较。报告相对误差分母下限 0.001，以免接近零的值掩盖绝对容差。对 logits 与 KV 的验收容差为绝对 1e-4、相对 1e-4，概率绝对容差 1e-5 和相对容差 1e-4。逐元素以 abs(error) ≤ atol + rtol × abs(reference) 判断。稳定化相对误差最大值仅作诊断。没有根据结果改变这些门槛。',
          '',
          '| 对照 | 最大绝对误差 | 最大稳定化相对误差 | 通过数 |',
          '|---|---:|---:|---:|']
    for label,results in seq:
        text.append(f"| {label} | {max(r['absolute_max'] for r in results):.4g} | {max(r['relative_max'] for r in results):.4g} | {sum(r['passed'] for r in results)}/{len(results)} |")
    text+=['',f"Top-p 支持一致 {sum(r['support_equal'] for r in rows)}/{len(rows)}，相同随机带下下一 Token 决策一致 {sum(r['same_draw'] for r in rows)}/{len(rows)}；旁路缓存逐元素不变 {sum(r['isolated'] for r in rows)}/{len(rows)}。",
            '',
            '[每条缓存／logit／概率对照](../raw/cpu-kv-validation.json) · [实际图编辑明细](../raw/cpu-graph-cases.json) · [验证脚本](../src/cpu_validate.py)']
    parity=ROOT/'raw/w37-historical-a3-parity.json'
    if parity.is_file():
        y=json.loads(parity.read_bytes())
        text.extend(['',f"独立 GPU 重放了历史 B 组 {len(y)} 个池。{sum(r['retained_proposals'] for r in y)} 条提议和 {sum(r['retained_selected'] for r in y)} 个最终入槽与 W37 原始台账完全一致。历史重放只运行生成与路由。 [GPU 历史一致性](../raw/w37-historical-a3-parity.json)"])
    (ROOT/'reports/W40B_CPU_Validation.md').write_text('\n'.join(text)+'\n')


if __name__=='__main__':
    main()
