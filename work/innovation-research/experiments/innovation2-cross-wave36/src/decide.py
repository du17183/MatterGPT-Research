"""Apply the generation-only screening arithmetic and record its limits."""
import json
from pathlib import Path

from screen import MIXES

ROOT=Path(__file__).resolve().parents[1]
read=lambda p:json.loads(p.read_bytes())


def main():
    source=read(ROOT/'raw/first-departure-50.json')
    rows=source['rows']
    policies=source['policies']
    oracle=source['baseline_oracle']
    actual=source['baseline_actual']
    threshold=actual//20+1
    assert len(rows)==64 and len(policies)==50
    def rank(r):
        name,v=r
        return (-v['potential_new_oracle_delivery'],-v['low_oracle_changed'],
                v['pools_with_cohort'],v['total_support_positions'],name)
    selected,stats=min(policies.items(),key=rank)
    guard,index=selected.split('/')
    rule,pattern,coord,points=MIXES[int(index)]
    policy=dict(signal=rule,design='temporal24',points=points,pattern=pattern,coordination=coord,guard=guard)
    projected=stats['potential_new_oracle_delivery']
    gate=projected>=threshold
    (ROOT/'config/rules.json').write_text(json.dumps(dict(bridge=policy),indent=2)+'\n')
    status=dict(policies=len(policies),archive_pools=len(rows),
                original_observed_delivered=actual,original_pool_oracle=oracle,
                strict_new_delivery_threshold=threshold,branch_rule=selected,
                optimistic_new_oracle_delivery=projected,best_stats=stats,
                development_experiment_warranted=gate)
    (ROOT/'raw/cpu-gate.json').write_text(json.dumps(status,indent=2)+'\n')
    skeptical='CPU 筛查放行一个独立的开发配对。' if gate else '此组规则在归档面板上未达到 5% 对应的生成增量，未提交新一轮 GPU 复验。'
    report=f"""# 第 36 轮　保留候选锚的多阶段协同

对 Q01 的 64 个归档候选池、384 条生成路径，核对冻结 C2 和 Top-p 支持，并比较 10 种在线锚分支保护规则和 5 种多阶段随机流。保护规则只使用当前生成的图描述与分支编号。每组规则只追踪到归档路径的第一次分叉。第一次分叉前可直接校验采样输出，分叉后未执行续生成和 B3。

旧路由交付 {actual} 份，固定旧候选池事后最多 {oracle} 份。至少增加 {threshold} 份才跨过 5%。筛查排名第一的是 {selected}，在 {stats['changed_pools']} 个组成出现确定的首次分叉，其中 {stats['low_oracle_changed']} 个属于旧 Oracle 未满额组成。以每个分叉组成全部填满为乐观条件，生成本身最多可释放 {projected} 个旧 Oracle 缺额。该数值只对应当前归档组成、随机种子和估计口径，未预测新候选的合理性、唯一性或吞吐。

{skeptical}

[50 项原始统计](../raw/first-departure-50.json) · [CPU 筛查决策](../raw/cpu-gate.json) · [本轮配置](../src/screen.py) · [冻结概率筛查代码](../../innovation2-cross-wave34/src/first_departure.py)
"""
    (ROOT/'reports/First_Departure.md').write_text(report)
    print(status)


if __name__=='__main__':
    main()
