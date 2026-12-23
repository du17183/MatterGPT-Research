"""Produce the P437 evidence matrix and section-level decisions."""
from collections import Counter,defaultdict
from csv import DictReader
from pathlib import Path
from shutil import copyfile
from statistics import median
import json

from registry import CASES,ROOT,REG,write_csv

FINAL=ROOT/'P437_final_decision'


def read_csv(p):
    with p.open(newline='') as f:return list(DictReader(f))


def note(name,value):
    (FINAL/f'P437_{name}.md').write_text(value.strip()+'\n')


def table(name,rows):
    write_csv(FINAL/f'P437_{name}.csv',rows)


def percent(p):return f'{100*float(p):+.2f}%'


def effect(r):
    return f'{percent(r["full_gain"])} [{percent(r["full_lo"])}, {percent(r["full_hi"])}]'


def measured(phase):
    p=ROOT/'full'/phase/'effects.csv'
    return read_csv(p) if p.is_file() else []


def optional_rows(path):
    return read_csv(path) if path.is_file() else []


def main():
    registry=read_csv(REG/'P416_20_Directions_Registry.csv')
    assert len(registry)==20
    rows=[]; individual=[]
    for t in registry:
        ident=t['id'];d=ROOT/t['directory']; n=int(ident[1:]);prefix=f'P{416+n}_{ident}'
        decision=json.loads((d/'decision.json').read_text())
        raw=read_csv(d/f'{prefix}_Results.csv')
        measured_row=lambda r:r.get('status') not in ('ALREADY_COVERED','EXCEPTION')
        has_capped=any(r.get('level')=='STAGE2_CAPPED' for r in raw)
        source={'source':'src/difference.py;src/fd_pilots.py' if n<=8 else 'src/systems.py;src/system_pilots.py'}
        if n in (16,17,18):source={'source':'src/ordered_kernels.py;src/ordered_metric.c;src/system_pilots.py'}
        if decision['status']=='ALREADY_COVERED':source={'source':t['historical_overlap']}
        evidence=dict(id=ident,name=t['name'],local_decision=decision['status'],eligible=decision.get('eligible',False),
                      numerical_contract=t['numerical_contract'],reason=decision['reason'],measurement_rows=sum(measured_row(r) for r in raw),
                      stage2_endpoints=sum(r.get('status')=='MEASURED' and r.get('level')=='STAGE2_CAPPED' for r in raw),
                      median_analytic_gain=decision.get('accuracy_gain'),median_timing_gain=decision.get('micro_gain'),
                      solver_quality_gate=decision.get('worst_end_delta'),evidence=f'{t["directory"]}/{prefix}_GO_STOP.md',**source)
        individual.append(evidence)
        for r in raw:rows.append(dict(id=ident,**r))
        local_dir=d/'configuration.json'
        local_dir.write_text(json.dumps(dict(candidate=ident,preflight=t['preflight_decision'],physics=t['numerical_contract'],
                          active_data='../manifests/micro_roster.json',source=source['source'],case_evidence=evidence['evidence'],
                          eligible_for_full=decision.get('eligible',False),gpu_hours=0),indent=2)+'\n')
    for x in optional_rows(ROOT/'P432_B16_objective_dag_fusion/P432_B16_Strong_Broadcast_Control.csv'):
        rows.append(dict(id='B16',level='BROADCAST_CONTROL',hot_wall_s=x['median_s'],physical_calls=x['physical_calls_per_rep'],**x))
    dev,ind=measured('development'),measured('independent')
    receipts=optional_rows(ROOT/'full/development/paired_receipts.csv')+optional_rows(ROOT/'full/independent/paired_receipts.csv')
    development_lock=ROOT/'manifests/full_development_gate.json'
    entered=json.loads(development_lock.read_text())['admitted'] if development_lock.is_file() else []
    min_full=[r for r in dev if r['candidate']=='numpy' and r['reference'] in ('original','broadcast')]
    confirmed=[r for r in ind if r['candidate']=='numpy' and r['reference'] in ('original','broadcast')]
    upgraded=len(confirmed)==4 and all(r['passed']=='True' for r in confirmed)
    already=Counter(r['local_decision'] for r in individual)
    def final_status(r):
        if r['id']=='B18':return 'STOP'
        if r['id']!='B16':return r['local_decision']
        if upgraded:return 'GO'
        if entered:return 'CONDITIONAL_GO'
        if not dev:return 'INCONCLUSIVE'
        base=[x for x in min_full if x['reference']=='original']
        return 'ENGINEERING_ONLY' if len(base)==2 and all(x['exact']==x['n'] for x in base) else 'STOP'
    for r in individual:
        r['final_status']=final_status(r)
    conclusion='B3+B16 升级' if upgraded else 'B3 保持原样'
    frontier=' · '.join(f'{k} {v}' for k,v in sorted(already.items()))
    summary_rows=[]
    for r in min_full:
        summary_rows.append(f'| {r["protocol"]} | {r["reference"]} | {r["exact"]}/{r["n"]} | {r["reached_stage2"]}/{r["n"]} | {r["cifs"]} | {effect(r)} | {r["passed"]} |')
    full_text='\n'.join([
        '| 协议 | 参照 | 严格一致 | 进入 Stage 2 | 写出 CIF | 完整 P96 降时与 95% CI | 过门 |',
        '| --- | --- | --- | --- | --- | --- | --- |',*summary_rows]) if summary_rows else '完整 P96 配对尚无可用于统计的收据。'
    statuses=Counter(r['final_status'] for r in individual)
    full_variants={(r['protocol'],r['candidate'],r['reference']):r for r in dev}
    micro_contexts=4
    top='B16 进入完整开发；强对照为不跨批缓存常量的常规 NumPy 批转换。' if dev else 'B16 唯一进入完整开发尝试；整程数据不足。'
    blocked='未通过完整开发门，独立确认 NOT_RUN。' if not entered else ('独立确认样本不足或执行未形成完整比较。' if not ind else '独立确认已执行，按完整对照结果裁决。')
    note('README', f'''# P416–P437 · {conclusion}

CPU 首检覆盖 20 个方向。初步裁决为 {frontier}。历史复用和新测分开。{top} {blocked} 本轮使用 0 GPU·h。

{full_text}

- [20 项对照](P437_20_Directions_Comparison.csv) · [CPU 原始汇总](P437_CPU_Pilot_Results.csv) · [最终裁决](P437_GO_STOP_Decision.md)
- [贡献排序](P437_Second_Contribution_Ranking.md) · [论文措辞](P437_Thesis_Contribution_Recommendation.md) · [复现步骤](../reproduction/README.md)
''')
    copyfile(REG/'P416_20_Directions_Registry.csv',FINAL/'P437_20_Directions_Registry.csv')
    copyfile(REG/'P416_Literature_Audit.md',FINAL/'P437_Literature_Audit.md')
    table('20_Directions_Comparison',individual)
    table('B3_Source_Changes', [dict(id=r['id'],frozen_baseline='P406/P410 native_original',freeze_changed=False,
                                   prototype=r['source'],scope=r['numerical_contract']) for r in individual])
    table('CPU_Pilot_Results',rows)
    table('Top5_Deep_Validation',dev+[dict(candidate=t['id'],phase='development',status='NOT_RUN_NOT_ADMITTED')
                                                for t in individual if t['id']!='B16'])
    table('Independent_Confirmation',ind or [dict(candidate='B16',phase='independent',status='NOT_RUN',planned_distinct_compositions=30,
                                                   actual_independent_structures=0,reason=blocked)])
    table('Gradient_Accuracy',[r for r in rows if r.get('analytic_rel_l2') not in (None,'') or r.get('gradient_exact') in ('True','False')])
    stage2=[r for r in rows if r.get('level')=='STAGE2_CAPPED']
    table('Trajectory_Consistency',stage2+optional_rows(ROOT/'full/development/parity_pairs.csv')+optional_rows(ROOT/'full/independent/parity_pairs.csv'))
    units=[r for r in rows if r.get('physical_calls') not in (None,'') or r.get('physical') not in (None,'')]
    table('Physical_Evaluation_Budget',units+[dict(id='B16_FULL',level='FULL_P96',**r) for r in receipts])
    table('Runtime_Results',[r for r in rows if r.get('hot_wall_s') not in (None,'') or r.get('stage2_seconds') not in (None,'')]+dev+ind)
    table('Memory_Results',[r for r in rows if r.get('peak_rss_kib') not in (None,'')]+
                      [dict(id='B16_FULL',level='FULL_P96',**r) for r in receipts])
    note('Historical_Deduplication','''# 历史去重和证据身份

P343–P347 N06 已研究结合局部曲率和分支裕量的步长，B01 的新试验只检验固定 box 尺度，B03 检验实际 FP64 差值与 ULP 的信号见证。N19/N20 已覆盖换元与约束映射，N14/N03 已覆盖割线拒收和历史预测，N08 已完成固定分支复步与 P6 对照，分别复用为 B06/B15/B19。P348–P352 给出真实解析参照、有序目标与 2/3 点对照，并记录普通向量化误差。P353–P362 是目标构造和 NequIP 的前后开销，B16 针对中间 Stage 2 的每扰动度量计算。P359 K09 的无损低精度先例在 NequIP 保存张量上，B18 用的是 P96 坐标转换静态矩阵，试验未找到可精确压缩的状态。

P363–P370 的 B11 是工作数组分块，P381–P386 是跨请求 S01 调度，区别于本轮 B11–B13 的每梯度行、固定树和跨上下文块调度。P396–P400 消除 maxfun 语义误计。P401–P406 固化 B3 的有序归约和严格预算，P407–P410 固化系统，P411–P415 的自适应 D4 裁决保持 STOP。本轮采用同一物理目标，外层候选选择保持冻结。历史全量证据来源见 P416 文件级 SHA 表。

[P416 证据注册](../P416_research_registry/P416_Historical_Sources.json) · [逐项去重](P437_20_Directions_Registry.csv)
''')
    note('Algorithm_Combination_Analysis', f'''# 组合候选的证据

| 组合 | 当前证据 | 裁决 |
| --- | --- | --- |
| A 自适应步长与误差指标 | B04 的局部误差改善 99.66%，最差等预算 Stage 2 目标高 38.85%；B07 的误差改善 8.40%，最差目标高 2.78% | STOP，额外 stencil 工作和最终目标必须一起计入 |
| B 异步有序提交与二维批量 | B12 局部结果逐位一致，相对同步分块降时 9.76%，相对原 B3 慢 67.9%，B13 的同核调度也更慢 | ENGINEERING_ONLY |
| C 运行时守卫 | 定向抽查覆盖 25/39 个被扰动比较，低于相同开销的随机抽查 28/39，普通 NumPy 偏差仅覆盖 1/3。完整预算回退在发现异常后可保留原结果 | ENGINEERING_ONLY，部分抽查无法承担完整保护合同 |
| D 求解器感知控制 | 旧曲率对拒收无候选增量，真实轨迹的预计算结果见 B14。新增并行推测的代价属于同一预算 | STOP，保留已有的优化器 |
| E 保序度量构造 | B16 通过局部准入，B17 对 NumPy 增量仅 7.13%。B18 的静态矩阵 0/12 可精确压缩；整程对照另报 | {final_status(individual[15])} |

{full_text}
''')
    note('Second_Contribution_Ranking',f'''# 第二贡献优先级

1. 原 B3，具有独立样本的端到端收益和逐位求解合同。
2. B16，具有可直接沿用原求解器的保序子表达式复用。判断贡献的主对照是常规 NumPy 批转换。
3. B09、B20，可作为诊断与运行环境保护。抽查漏检、未见真实跨硬件验证。
4. B12、B17，有保真证据和有限局部收益。达到同资源强基线之上的全链收益仍未有独立证据。

最终采用 **{conclusion}**。{blocked}
''')
    note('Final_Algorithm_Definition',f'''# 正式第二创新点 · {conclusion}

沿用 P406 的“求解语义保持的保序 FP64 批量有限差分与物理评价预算控制”。对于真实目标 f(x)，根据边界用冻结单边扰动得到可表示坐标 \(x_i'\)。每次 FG 先检查与预留整梯度所需预算，按批求相同目标，返回前以原坐标回填 \(g_i=(f(x+(x_i'-x_i)e_i)-f(x))/(x_i'-x_i)\)。原生停止和严格物理评价预算分别报告，严格合同下不得提交不完整梯度。C2 冻结。

B16 的附加候选只在度量构造时复用 \(c_{{ij}}=(M_{{ij}}/\sqrt{{M_{{ii}}}})/\sqrt{{M_{{jj}}}}\)。沿原顺序计算 \(G_{{ij}}=(c_{{ij}}\sqrt{{x_{{s(i)}}}})\sqrt{{x_{{s(j)}}}}\)。原 F 项、归约、求解器和预算保持一致。常规广播对照每批重筹一次常量。{blocked}
''')
    note('Thesis_Contribution_Recommendation', f'''# 论文第四章建议

继续以 P406 的 58 个持出组成支撑 B3，原生停止合同中完整 P96 降时为 7.05%［3.30%, 10.33%］，严格物理预算合同为 5.14%［0.58%, 9.67%］。进入 Stage 2 的 51 个配对具有原求解轨迹和 CIF 字节一致性。新试验作为数值分析与计算机制消融直接引用证据。

可以陈述，提高差分局部精度在当前 Stage 2 实验中未必能改善等评价预算的末端目标。B16 的整程结果须同时列原 B3 和 NumPy 批转换。运行时守卫仅说明对本次注入偏差的识别；工程检查不能承诺普遍故障覆盖。{blocked}
''')
    note('GO_STOP_Decision',f'''# {conclusion}

20 个方向的终判统计为 `{dict(statuses)}`。B06/B15/B19 复用旧实验。B01、B03、B04、B07、B08 的真实局部梯度精度点估计有所不同，均未达到对简单对照、等物理预算端点和终止质量的联合准入。保持梯度微基准与真实求解轨迹的口径分开。B12 在局部保持索引与梯度身份，B09 和 B20 提供诊断性价值。

{full_text}

完整开发比较为同一 12 个组成的配对，失败留在分母，20,000 次按组成重抽。B16 的局部 77.42% 降时针对扰动目标批次。交错热测相对常规 NumPy 批广播的独立局部降时为 4.73%。整程 CPU 时计包括重建其余阶段。{blocked} 0 GPU·h。

B14 早期的 0/0 是数组哈希串联格式错误，无推测命中率结论。修订后为 0/292。修正只恢复同一历史身份核查，保留早期输出。软件线程验证支持同机合同，其他硬件未验证。微测 RSS 是进程峰值，与分臂新进程峰值不同。B16 第一次冷启动有 4 条零 P96 的失败记录。旧开发名单有 P410 正式请求和 P414 目标交叠，零完成结果时已废止并重新封存 12 个无交叠组成。重新启动沿用 P96 的 420 秒准备以及 90 秒单请求限制。[名单复核](../manifests/development_roster_addendum.md)
''')
    table('Next_Research_Directions',[
        dict(rank=1,topic='P406 B3 formal retention',status='RETAIN',gate='冻结原始目标、FG、数值和预算合同'),
        dict(rank=2,topic='B16 ordered invariant metric reuse',status=final_status(individual[15]),gate='等预算全链与最强广播参照均超过预写门，再上独立组成'),
        dict(rank=3,topic='B09 deterministic runtime guard',status='ENGINEERING_ONLY',gate='自然故障覆盖与同预算可靠恢复才能升级'),
        dict(rank=4,topic='B20 portability',status='ENGINEERING_ONLY',gate='跨架构先逐项验证同合同，分别统计位级、轨迹及结构等价'),
    ])
    print(conclusion,dict(statuses),len(rows),'pilot rows',len(receipts),'full receipts',flush=True)


if __name__=='__main__':main()
