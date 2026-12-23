"""Summarize completed midstream experiments and report the independent denominators."""
from collections import Counter
import json
from pathlib import Path

HERE=Path(__file__).resolve().parents[1]
EXPS=HERE.parent
GPU={21:('整数绕行秩引导','joint'),23:('相似分支的短时窗口','window'),
     26:('候选内部精确周期边重复纠正','repair'),
     27:('非主模态概率保留','window'),28:('Transformer 注意力历史掩码','window')}
CPU={22:'同一规范胞元内的中段位移分离',24:'未完成分支 KV 状态移植',
     25:'即将发生的第二端点冲突',29:'已完成同胞图的中段约束',30:'单步注意力概率混合'}


def read(path):
    return json.loads(path.read_bytes())


def main():
    lines=['# 中段无训练解码的复验进度','','暂停原子声明置换和首边校准后，新增中段解码系列。试验保持各组成六个候选、三个 B3 请求。原六候选主控实际也使用六个提议，固定共享快版按历史真实三提议配置单独保留。下表开发增量相对于同预算的原六候选。','',
           '| 轮次 | 实测机制 | 合理唯一 CIF | 原六／试验 CIF/min | 完整吞吐变化 | 开发 |','| --- | --- | ---: | ---: | ---: | --- |']
    aggregate=Counter()
    for n,(title,arm) in GPU.items():
        exp=EXPS/f'innovation2-cross-wave{n}'
        audit=exp/'raw/audit-dev.json'
        report=exp/'reports/Decision.md'
        if not audit.exists() or not report.exists():
            continue
        record=read(audit)
        if not record['gate']:
            continue
        totals=record['pooled']
        a,b=totals['six'],totals[arm]
        s=record['gate']
        label='GO' if s['pass_development'] else 'STOP'
        lines.append(f"| {n} | {title} · [记录](../../innovation2-cross-wave{n}/reports/Decision.md) | {a['unique']} → {b['unique']} | {a['rate']:.2f}／{b['rate']:.2f} | {s['throughput_pct']:+.2f}% | {label} |")
        aggregate['runs']+=len(record['blocks'])*len(record['pooled'])
        aggregate['compositions']+=len(record['blocks'])*8
        f=exp/'raw/audit-formal.json'
        if f.exists():
            aggregate['formal_groups']+=len(read(f)['blocks'])
    lines+=['',f"合计 {aggregate['compositions']} 个开发组成、{aggregate['runs']} 次 4090 冷启动至 D4 运行、{aggregate['formal_groups']} 个已完成正式组。CPU 先导和运行前退出的预检均不计。",'','## CPU 条件上界关闭的分支','']
    for n,name in CPU.items():
        lines.append(f"- {name}。[第 {n} 轮证据](../../innovation2-cross-wave{n}/reports/Decision.md)")
    lines+=['','开发数量与完整吞吐须同时相对同预算基线严格超过 5%，且合理数和联合属性护栏保持。正式仍为六组逐组严格超过固定共享 10%。C2、B3、E3、D4 和权重冻结。核验 R2，R3 继续暂缓。']
    (HERE/'reports/Middle_Decode_Overview.md').write_text('\n'.join(lines)+'\n')


if __name__=='__main__':
    main()
