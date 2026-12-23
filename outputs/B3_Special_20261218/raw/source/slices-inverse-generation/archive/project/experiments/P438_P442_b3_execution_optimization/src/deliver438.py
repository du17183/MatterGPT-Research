"""Render the local audit tables from sealed execution receipts."""
from collections import defaultdict
from statistics import median
import sys

from common438 import D, R, digest, csvs, read, table, put
from stat438 import BOOT, BOOT_SEED, METRICS, aggregate_micros, compare, qtile


def md(path,text):
    path.write_text(text.rstrip()+'\n')


def save(number,name,rows):
    table(D[number]/f'P{number}_{name}.csv',rows)


def note(number,name,text):
    md(D[number]/f'P{number}_{name}.md',text)


def final(name,rows):
    table(R/f'P442_{name}.csv',rows)


def final_note(name,text):
    md(R/f'P442_{name}.md',text)


def simple(row,*keys):
    return {k:row[k] for k in keys}


def flatten_runtimes(rows):
    return [{k:v for k,v in a.items() if k not in ('record','original_composition_label')} for a in rows]


def profile_report():
    rows, pairs, diffs=compare('P438')
    assert len(pairs)==12 and all(x['exact'] for x in pairs)
    baseline={a['case']:a for a in rows if a['arm']=='original'}
    outer=[]; inner=[]; costs=defaultdict(float); metrics=defaultdict(float)
    for r in rows:
        if r['arm']!='profile':
            continue
        folder=(R/r['receipt']).parent
        raw=read(folder/'outer_profile.json')
        cols=dict(case=r['case'],composition=r['composition'],stratum=r['stratum'],
                  probe_full_s=r['wall_s'],baseline_full_s=baseline[r['case']]['wall_s'])
        for label, c in raw.items():
            outer.append(cols|dict(phase=label)|c)
            costs[label]+=c['exclusive_s']
        for k,z in enumerate(r['record']['optimizer']):
            f=read(folder/f'inner_profile_{k}.json')
            spans=f['spans']
            objective_group=spans.get('batched_objective',{}).get('exclusive_s',0.)
            fine=sum(x[0] for x in f['inside_objective'].values())
            for label,c in spans.items():
                if label=='batched_objective':
                    inner.append(cols|dict(phase='batch_objective_residual',layer='additive',
                        seconds=max(0.,objective_group-fine),calls=c['calls']))
                else:
                    inner.append(cols|dict(phase=label,layer='additive',seconds=c['exclusive_s'],calls=c['calls']))
            for label,(seconds,calls) in f['inside_objective'].items():
                inner.append(cols|dict(phase=label,layer='additive',seconds=seconds,calls=calls))
            residual=max(0.,z['stage2_wall_s']-sum(x['exclusive_s'] for x in spans.values()))
            inner.append(cols|dict(phase='unassigned_solver_and_python',layer='additive',seconds=residual,calls=None))
            inner.append(cols|dict(phase='Stage2_outer_minus_timed_solver',layer='outside_timed_solver',
                seconds=max(0.,raw['stage2_solver']['exclusive_s']-z['stage2_wall_s']),calls=1))
    for row in inner:
        if row['layer']=='additive':
            metrics[row['phase']]+=row['seconds']
    orig=sum(r['wall_s'] for r in baseline.values())
    initial=sum(r['stage2_s'] for r in baseline.values())
    probe=sum(r['wall_s'] for r in rows if r['arm']=='profile')
    budgets=[]
    def add(name,seconds,total,kind):
        p=seconds/total
        budgets.append(dict(phase=name,source=kind,total_s=seconds,denominator_s=total,share_pct=100*p,
            optimistic_pct=100*p,full_speedup_limit=1/(1-p),if_local_1_2x_pct=100*p*(1-1/1.2),
            if_local_1_5x_pct=100*p*(1-1/1.5),if_local_2x_pct=50*p))
    for stage,seconds in sorted(costs.items(),key=lambda m:-m[1]):
        add(stage,seconds,probe,'instrumented outer, observed')
    add('frozen_B3_timed_solver',initial,orig,'uninstrumented P406 solver clock')
    add('outer_solver_residual_not_attributed',costs['stage2_solver']-sum(r['stage2_s'] for r in rows if r['arm']=='profile'),
        probe,'outside solver timer, split unknown')
    for stage,seconds in sorted(metrics.items(),key=lambda m:-m[1]):
        add(stage,seconds,probe,'instrumented solver-exclusive')
    save(438,'Full_P96_Profile',outer);save(438,'B3_Internal_Profile',inner)
    save(438,'Memory_Profile',[simple(r,'case','arm','rss_start_kib','rss_end_kib','peak_rss_kib') for r in rows])
    save(438,'CPU_Resource_Profile',[simple(r,'case','arm','cpus','cpu_s','wall_s','child_cpu_s','voluntary_switches','involuntary_switches','cold_job') for r in rows])
    save(438,'Optimization_Priority',budgets)
    elim=next(r for r in budgets if r['phase']=='frozen_B3_timed_solver')
    note(438,'Amdahl_Analysis',f"""# P438 整程耗时与优化上限

12 个不同组成、24 次完整 P96。探针与冻结 B3 的 Objective、Gradient、求解轨迹、物理评价和 CIF 全部 12/12 一致。物理评价跨度 {min(r['physical'] for r in baseline.values()):.0f}–{max(r['physical'] for r in baseline.values()):.0f}。历史难度分层只用于选样，本轮状态单列。

探针独占总和的 GFN-FF 辅助过程为 **{100*costs['GFN_FF_helper_init_execution']/probe:.2f}%**，NequIP 精修为 **{100*costs['nequip_refinement']/probe:.2f}%**。未装探针的 12 组总墙钟 {orig:.3f} s，冻结 Stage 2 求解器内部计时 {initial:.3f} s，占 **{elim['share_pct']:.2f}%**。探针总墙钟 {probe:.3f} s。探针 Stage 2 外围边界另含包装器初始化、收据摘要和跟踪 I/O。外围与内层求解计时差 {costs['stage2_solver']-sum(r['stage2_s'] for r in rows if r['arm']=='profile'):.3f} s，具体子项占比未核查。父阶段和内层指标分开列出，汇总使用独占时间。

在这组请求中，理论上消除全部冻结 Stage 2 求解时间最多降低完整 P96 墙钟 {elim['optimistic_pct']:.2f}%。把整个 Stage 2 变快 1.2×、1.5×、2×，分别对应整程降时 {elim['if_local_1_2x_pct']:.2f}%、{elim['if_local_1_5x_pct']:.2f}%、{elim['if_local_2x_pct']:.2f}%。公式为 S_total = 1 / ((1−p) + p/S)，整程降时为 p(1−1/S)。共享负载和输入分布会改变 p。

单独 dtype 转换成本无法从 NumPy 隐式调用中分离。未分配求解器时间含优化器调用、Python、跟踪哈希等。RSS 生命周期峰值带有之前请求的历史，另报进出 RSS。
""")
    note(438,'GO_STOP_Decision',"""# P438 PASS

真实 P96 和 B3 的主要耗时已定位。继续按固定小样本检查外围内存、执行并行与复用；B3 的优化上限参考未装探针的真实求解计时。""")
    return rows,pairs,diffs,outer,inner,budgets


def workspace_report():
    rows,pairs,ef=compare('P439')
    local=csvs(R/'raw/micro/workspace.csv')
    by=aggregate_micros('workspace')
    mem=[simple(r,'case','mode','arm','rss_start_kib','rss_end_kib','peak_rss_kib') for r in rows]
    save(439,'Preallocation_Results',[r for r in by if r['arm'] in ('original','points_reuse','result_reuse','workspace')])
    save(439,'Workspace_Reuse_Results',by)
    save(439,'Memory_Layout_Comparison',[r for r in by if r['arm'] in ('original','workspace','fortran')])
    save(439,'Python_Overhead',[r for r in ef if r['arm'] in ('budget_reuse','workspace')])
    save(439,'RSS_Analysis',mem)
    save(439,'Gradient_Consistency',pairs)
    save(439,'Runtime_Results',ef)
    ties=sum(x['exact'] for x in pairs)
    note(439,'GO_STOP_Decision',f"""# P439 STOP

Native 与 Hard 各 8 个配对组成。全量 {ties}/{len(pairs)} 配对通过完整求解与证据合同。{len(local)} 行局部观测涵盖扰动矩阵和结果分配、C/F 布局、合并复用及预算事件路径。各配置未观察到达到预设放行门槛的完整 P96 收益。

合并复用省去重复分配大数组，广播拷贝仍覆盖每个扰动行。tracemalloc 是 Python 与已接入 Tracemalloc 的 NumPy 分配峰值。NumPy 工作集列为数组上界估算，显式复用缓冲区按实际字节另列。RSS 含 NequIP、缓存、分配器和先前请求。预算事件快捷路径在异常注入测试中维持拒绝、收费和事务语义。
""")
    return rows,pairs,ef,by


def parallel_report():
    rows,pairs,ef=compare('P440')
    local=aggregate_micros('parallel')
    multi=csvs(R/'raw/P440/throughput.csv')
    source=R/'raw/P440_failed_blas4'
    completed=list(source.rglob('receipt.json'))
    failure=read(R/'runtime/workers_blas4_failure/fatal.json')
    job=next((source/'latency/inner_blas4').rglob('worker_logs/0000.log'))
    reject=[dict(scenario='inner_blas4',status='SEGFAULT_STOP',first_full_request=1,
                 previous_arms_completed=len(completed),worker_exit=-11,receipt_available=False,
                 higher_threads_only_local_test=True,log=str(job.relative_to(R)),reason=failure['error'])]
    save(440,'Threading_Profile',local+reject)
    save(440,'Synchronous_Parallel_Results',[r for r in ef if r['arm']=='sync'])
    save(440,'Async_Ordered_Commit',[r for r in ef if 'async' in r['arm'] or 'dynamic' in r['arm']])
    save(440,'Worker_Scaling',local)
    profiles=[]
    for r in rows:
        masks=list(r['record'].get('thread_masks',{}).values())
        requested=set(r['record']['cpus'])
        profiles.append(simple(r,'case','scenario','measurement','wall_s','cpu_s','cpus','blas','voluntary_switches','involuntary_switches','peak_rss_kib')
            |dict(thread_count_snapshot=len(masks),all_threads_within_requested_cpus=bool(masks) and all(set(x)<=requested for x in masks),
                   cpu_utilization=r['cpu_s']/(r['wall_s']*len(requested))))
    save(440,'CPU_Oversubscription',profiles+reject)
    save(440,'Trajectory_Consistency',pairs)
    save(440,'Single_Reconstruction_Latency',[r for r in ef if r['measurement']=='single_latency'])
    save(440,'Multi_Reconstruction_Throughput',multi)
    note(440,'Thread_Safety_Audit',"""# P440 并发合同

P437 B12/B13 已有异步有序提交与动态分配。本次只测试持久线程局部内核和队列、粗粒度块与固定工作量规则。旧实现见 P416_P437_b3_algorithm_enhancement_discovery/src/ordered_kernels.py 和 src/systems.py。动态规则只根据当前扰动行数和图边数触发。受给定核心数限制，未根据未来耗时或机器全局负载调度。

有序索引切片在当前 FG 内只读。每个内部线程有独立 Kernel、C 函数句柄和坐标临时数组。整梯度由主线程预留与结算。任一块失败时等待其余已派发任务离开，整批作为不确定物理评价回放，原始梯度未提交。raw/micro/fail_closed.json 提供注入失败及越界预留交易记录。每行 C reducer 的顺序维持不变。

所有整程比较用同样 4 个物理核心。跨晶体基线用 4 个进程各占一核。内部并行用一个进程占 4 核。普通 BLAS、OpenMP、Torch 和 NequIP 使用单线程环境。报告含运行末线程 affinity 快照、核秒、占用率与上下文切换。GFN-FF 内部活跃线程未逐时采样。各块最长耗时、工作时间和整批墙钟见 Worker Scaling 表。

整程 BLAS4 的首个请求发生进程段错误。发生前使用在整个重建路径内启用的 BLAS4 上下文，现有日志无法定位根因。后续完整 P96 对照单列 BLAS1。局部 Objective 的 BLAS 1/2/4/8 尺度不覆盖整程衔接。
""")
    ok=sum(x['exact'] for x in pairs)
    rates={x:median(float(y['cif_per_min']) for y in multi if y['scenario']==x)
           for x in ('cross_crystal','async_intra','dynamic_intra')}
    note(440,'GO_STOP_Decision',f"""# P440 多核执行结果

BLAS1 完整 P96 的求解与证据合同通过 {ok}/{len(pairs)} 对。四核批量吞吐中位数，跨晶体 B3 为 {rates['cross_crystal']:.2f} CIF/min，单晶体内异步为 {rates['async_intra']:.2f}，动态方案为 {rates['dynamic_intra']:.2f}。两次重复的独立统计见吞吐表。BLAS4 全流程停止并保留段错误证据，仅报告局部尺度。联合准入必须同时满足整程门和吞吐门。
""")
    return rows,pairs,ef,multi


def aot_report():
    rows,pairs,ef=compare('P441')
    local=aggregate_micros('aot')
    comp=read(R/'manifests/aot.json');load=read(R/'raw/micro/cold_library.json')
    save(441,'JIT_AOT_Results',local)
    save(441,'Compile_Cold_Warm',[dict(gcc_wall_s=comp['seconds'],cdll_bind_s=load['aot_load_s'],
        no_fast_math=True,no_fma_contraction=True,build_sha=comp['sha256'])])
    save(441,'B16_Reuse_Results',[r for r in local if r['arm'] in ('original','metric_history','strict_metric','strict_workspace')])
    save(441,'Memory_Copy_Analysis',[simple(r,'arm','cores','persistent_alloc_bytes','numpy_working_bound_bytes',
        'tracemalloc_peak_bytes','rows_and_result_ms','scatter_gradient_ms') for r in local])
    save(441,'Stage2_Results',[r for r in ef if r['metric'] in ('stage2_s','median_fg_s')])
    save(441,'Full_P96_Results',[r for r in ef if r['metric'] in ('wall_s','cpu_s')])
    save(441,'Consistency_Results',pairs)
    history=csvs(R/'manifests/source_identity.csv')
    h=next(r['sha256'] for r in history if r['file'].endswith('/src/ordered_kernels.py'))
    note(441,'B16_Source_Audit',f"""# P441 B16 源码与算术审计

历史 OrderedMetric 在 P416_P437_b3_algorithm_enhancement_discovery/src/ordered_kernels.py，冻结 SHA256 为 {h}。本轮用历史 NumPy 度量构造分支复核，历史 C 度量分支保留此前结果。

StrictMetric 仅在已检查有限性和正对角的上下文下复用原算式的非对角因子，且要求当前平方轴长为正。每次覆盖可变周期项，逐元素仍用两次顺序乘法，沿用原批矩阵乘法、距离和 C 归约。Strict+Workspace 另保留不变周期块与已分配 metric/periodic 空间。遇到不支持条件走冻结 Kernel。

本地 GCC 编译 C 外围函数处理行复制、原索引回填和差分减除，没有替换物理目标。参数为 x86-64、FP64 禁止 fast-math 与 FMA 收缩。动态加载和本地冷启动独立记录。冻结解释器未发现 Numba/Cython。

历史与严格版只有在全部 Objective、Gradient、轨迹、CIF 和预算一致时才视为严格执行等价。真实胜负查看 Native/Hard 完整 P96 与核秒联合门。
""")
    warm={r['arm']:r for r in local}
    q=warm['strict_workspace']
    note(441,'GO_STOP_Decision',f"""# P441 度量复用与外围 AOT

局部代表状态上的 FG 中位数，从原始的 {warm['original']['local_fg_ms']:.3f} ms 降至严格度量复用加工作区的 {q['local_fg_ms']:.3f} ms。逐位通过 {q['exact']}/{q['states']}。C AOT 组合为 {warm['aot_all']['local_fg_ms']:.3f} ms。小数组的少量拷贝与回填不能抵消 ctypes 调用成本的证据来自这批真实快照。

历史复用、新严格复用和 C AOT 结果完整保留。逐位证据、Stage 2 局部降时与 Native/Hard 整程分别报告。P442 依照整程及核秒门登记。
""")
    return rows,pairs,ef,local


def table_gate(workspace,parallel,aot):
    ledger=[]
    multi=parallel[3]
    rates={x:median(float(y['cif_per_min']) for y in multi if y['scenario']==x)
           for x in ('cross_crystal','async_intra','dynamic_intra')}
    for phase, raw, effects in ((439,workspace[1],workspace[2]),(440,parallel[1],parallel[2]),(441,aot[1],aot[2])):
        by=defaultdict(dict)
        for e in effects:
            if e['measurement']!='multi_throughput':by[e['arm']][e['mode'],e['metric']]=e
        for arm, eff in by.items():
            wall={mode:eff.get((mode,'wall_s')) for mode in ('native','hard')}
            contract=all(x['exact'] for x in raw if x['arm']==arm)
            cpu_ok=all((x:=eff.get((mode,'cpu_s'))) and x['change_pct']>=0 for mode in wall)
            rate_ok=phase!=440 or rates.get(arm+'_intra',0)>rates['cross_crystal']
            qualified=contract and cpu_ok and rate_ok and all(x and x['change_pct']>=3 and x['ci_lo_pct']>0 for x in wall.values())
            local_fg=eff.get(('native','median_fg_s'),{})
            stage=eff.get(('native','stage2_s'),{})
            ledger.append(dict(phase=phase,arm=arm,all_pairs_exact=contract,CPU_core_seconds_non_increasing_both=cpu_ok,
              throughput_gate=rate_ok,native_full_pct=(wall['native'] or {}).get('change_pct'),
              native_full_lo=(wall['native'] or {}).get('ci_lo_pct'),native_full_hi=(wall['native'] or {}).get('ci_hi_pct'),
              hard_full_pct=(wall['hard'] or {}).get('change_pct'),hard_full_lo=(wall['hard'] or {}).get('ci_lo_pct'),
              hard_full_hi=(wall['hard'] or {}).get('ci_hi_pct'),native_FG_pct=local_fg.get('change_pct'),
              native_stage2_pct=stage.get('change_pct'),prereg_admission=qualified,
              reason='eligible' if qualified else ('numerical difference' if not contract else 'not through runtime, CPU and throughput gates')))
    ledger.append(dict(phase=440,arm='inner_blas4',prereg_admission=False,reason='SEGFAULT_STOP'))
    return ledger


def describe(phase,arm,mode,effects,metric='wall_s'):
    r=next((x for x in effects if x['phase']==phase and x['arm']==arm and x['mode']==mode and
            x['metric']==metric and x['measurement']!='multi_throughput'),None)
    if not r:
        return '未运行'
    return f"{r['change_pct']:+.2f}% [{r['ci_lo_pct']:+.2f}%, {r['ci_hi_pct']:+.2f}%]"


def finalists(ledger):
    """Consume independently selected rosters only after the relevant admission."""
    from common438 import key
    from campaign438 import compare_grid
    from identity438 import audit,comp
    import prepare438 as prep
    permitted=[x for x in ledger if x['prereg_admission']]
    index=[]
    if not permitted:
        for phase,n in (('development',20),('independent',30)):
            index.append(dict(stage=phase,status='NOT_RUN_PREREG_GATE',configured_minimum=n,
                              n_started=0,n_completed=0,reason='no eligible pilot'))
        partial=any((r.get('native_full_lo') or 0)>0 and (r.get('native_full_pct') or 0)>=3
                    for r in ledger)
        return ('INCONCLUSIVE' if partial else 'STOP'),index,[],[],[]
    chosen=sorted(permitted,key=lambda x:-min(x['native_full_pct'],x['hard_full_pct']))[:2]
    blocked,targets=audit()
    prep.composition=comp
    archive=prep.archive_pool(blocked,targets)
    sequence=[]
    for j in sorted(archive,key=lambda x:key('P442 v1 holdout|'+x['id'])):
        if j['composition'] not in blocked and j['target'] not in targets:
            sequence.append(j|{'raw_sha':key(j['raw'])})
            targets.add(j['target'])
            blocked.add(j['composition'])
    if len(sequence)<50:
        index.append(dict(stage='development_and_independent',status='DATA_BLOCKED',configured_minimum=50,
                          n_available=len(sequence),n_started=0,n_completed=0,reason='identity-distinct pool too small'))
        return 'DATA_BLOCKED',index,[],[],[]
    dev=sequence[:20]; hold=sequence[20:50]
    for name,v in (('development',dev),('independent',hold)):
        file=R/'manifests'/f'P442_{name}_roster.json'
        put(file,v)
        file.with_suffix('.sha256').write_text(f'{digest(file)}  {file.name}\n')
    all_rows=[]; all_pairs=[]; all_effects=[]
    for name,roster in (('development',dev),('independent',hold)):
        arms=tuple(r['arm'] for r in chosen)
        out='P442_'+name
        compare_grid(out,roster,('original',*arms),('native','hard'))
        rr,pp,ee=compare(out)
        all_rows.extend(rr);all_pairs.extend(pp);all_effects.extend(ee)
        index.append(dict(stage=name,status='COMPLETED',n_started=len(rr),n_completed=len(rr),configured_minimum=len(roster),
                          roster_sha=digest(R/'manifests'/f'P442_{name}_roster.json')))
        def through(a):
            domain={(x['mode'],x['metric']):x for x in ee if x['arm']==a}
            return all(x['exact'] for x in pp if x['arm']==a) and all(
                domain[m,'wall_s']['change_pct']>=3 and domain[m,'wall_s']['ci_lo_pct']>0 and
                domain[m,'cpu_s']['change_pct']>=0 for m in ('native','hard'))
        chosen=[r for r in chosen if through(r['arm'])]
        if not chosen:
            if name=='development':
                index.append(dict(stage='independent',status='NOT_RUN_DEVELOPMENT_GATE',configured_minimum=30,n_started=0,n_completed=0))
            return 'INCONCLUSIVE',index,all_rows,all_pairs,all_effects
    return 'ENGINEERING_GO',index,all_rows,all_pairs,all_effects


def full_report():
    p,w,h,a=profile_report(),workspace_report(),parallel_report(),aot_report()
    ledger=table_gate(w,h,a)
    put(D[442]/'P442_Frozen_Optimization_Config.json',dict(prereg_sha256=digest(R/'manifests/prereg.md'),
        baseline='P406 B3 native_original / hard_original', min_full_wall_reduction_pct=3,
        ci_lower_boundary='strictly positive',cpu_core_seconds='nonincreasing', max_candidates=2, bootstrap=BOOT,
        bootstrap_seed=BOOT_SEED, wall_timeout_s=90, hard_physical_evaluation_cap=15000,
        gpu_hours=0, native_and_hard_comparisons_separate=True, inputs=ledger))
    table(R/'tables/P442_Pilot_Admission.csv',ledger)
    decision,index,final_rows,final_pairs,final_effects=finalists(ledger)
    rows=p[0]+w[0]+h[0]+a[0]+final_rows
    comparisons=p[1]+w[1]+h[1]+a[1]+final_pairs
    effects=p[2]+w[2]+h[2]+a[2]+final_effects
    baselines=[dict(phase=phase,**raw) for phase,rr in [('P438',p[0]),('P439',w[0]),('P440',h[0]),('P441',a[0]),('P442',final_rows)]
               for raw in flatten_runtimes(rr) if raw.get('scenario',raw['arm']) in ('cross_crystal','original')]
    save(442,'Strong_Baseline_Results',baselines)
    save(442,'Independent_Test_Manifest',index)
    save(442,'Algorithm_Consistency',comparisons)
    counter_fields=('phase','case','arm','mode','repeat','measurement','ref_physical','new_physical','reference_force_calls',
        'new_force_calls','ref_rejected_fg','new_rejected_fg','ref_failed','new_failed','ref_uncertain','new_uncertain','same_physical_counts',
        'same_force_calls_outputs','reference_status','status','ref_receipt','new_receipt')
    budget=[simple(x,*counter_fields) for x in comparisons]
    runtime=[r for r in effects if r['metric'] in ('wall_s','stage2_s','median_fg_s')]
    cpu=[r for r in effects if r['metric']=='cpu_s']
    mem=[simple(r,'case','mode','arm','rss_start_kib','rss_end_kib','peak_rss_kib') for r in rows]
    save(442,'Physical_Evaluation_Results',budget)
    save(442,'Full_P96_Runtime',[r for r in runtime if r['metric']=='wall_s'])
    save(442,'CPU_Core_Seconds',cpu)
    save(442,'Throughput_Results',h[3])
    save(442,'Memory_Results',mem)
    save(442,'Paired_Effects',effects)
    final('B3_Execution_Optimization_Registry',ledger)
    final('Full_P96_Profile',p[3])
    final('B3_Internal_Profile',p[4])
    final('Preallocation_Results', csvs(D[439]/'P439_Preallocation_Results.csv'))
    final('Workspace_Reuse_Results', w[3])
    final('Parallel_Execution_Results', [r for r in effects if r['phase']=='P440'])
    final('JIT_AOT_Results', a[3])
    final_note('B16_Reuse_Analysis',(D[441]/'P441_B16_Source_Audit.md').read_text())
    for name,value,hashes in (
        ('Objective_Consistency','objective_bitwise',('ref_objective_sha','new_objective_sha')),
        ('Gradient_Consistency','gradient_bitwise',('ref_gradient_sha','new_gradient_sha')),
        ('Solver_Trajectory_Results','trajectory_bitwise',('ref_trajectory_sha','new_trajectory_sha','ref_cif_sha','new_cif_sha'))):
        final(name,[simple(r,'phase','case','arm','mode','measurement','repeat',value,*hashes,
                          'exact','changed_fields','ref_receipt','new_receipt') for r in comparisons])
    final('Physical_Evaluation_Count',budget)
    final('Runtime_Results',runtime)
    final('CPU_Core_Seconds',cpu)
    final('Memory_Results',mem)
    final('Independent_Confirmation',index)
    final('Paired_Effects',effects)
    wrong=[x for x in comparisons if not x['exact']]
    status=defaultdict(int)
    for r in rows:
        status[r['status']]+=1
    exact=sum(r['exact'] for r in comparisons)
    total_cpu=sum(r['cpu_s'] for r in rows)
    cold=[r['wall_s'] for r in rows if r['cold_job']=='True']
    startup=[]
    for key in ('workers_initial','workers_blas4_failure','workers'):
        path=R/'runtime'/key/'ready.json'
        if path.is_file():startup.append(read(path)['cold_seconds'])
    stage=next(r for r in p[5] if r['phase']=='frozen_B3_timed_solver')
    preliminary='完整 P96 与独立准入情况见两个决策表。'
    if decision in ('STOP','INCONCLUSIVE') and not final_rows:
        preliminary='没有试验配置同时达到两个完整 P96 合同的 3% 降时、区间下界大于零、核秒与一致性要求。20 对开发和 30 对独立确认均未启动。保留原始 B3。'
    def effect_for(mode, metric):
        return next(r for r in a[2] if r['mode']==mode and r['arm']=='strict_workspace' and r['metric']==metric)
    nv,hd,solver=effect_for('native','wall_s'),effect_for('hard','wall_s'),effect_for('native','stage2_s')
    native_effect=f"{nv['base_total']-nv['new_total']:.3f}"
    potential_mechanism=f"""
严格度量复用加工作区在 Native 完整 P96 的降时为 {nv['change_pct']:.2f}%，95% CI [{nv['ci_lo_pct']:.2f}%, {nv['ci_hi_pct']:.2f}%]。Hard 对应 {hd['change_pct']:.2f}%，95% CI [{hd['ci_lo_pct']:.2f}%, {hd['ci_hi_pct']:.2f}%]。Native 的 Stage 2 求解缩短 {solver['change_pct']:.2f}%。8 个组成上 Native 整程少用 {native_effect} 秒，其中计时的 Stage 2 只减少 {solver['base_total']-solver['new_total']:.3f} 秒。其余差额来自计时边界外，当前证据无法归因为度量复用。
"""
    msg=f"""# P442 {decision}

{preliminary}

{potential_mechanism}

P438–P441 共 {len(rows)} 个纳入统计的完整 P96 调用，共 {exact}/{len(comparisons)} 个比较配对满足求解与证据合同。P440 的第一回合 BLAS4 段错误和之前完成的 2 次调用单独保留，不能用于新的均衡配对。失败和未启动项均登记。分阶段报告保存原始结果和数值差异。

原冻结 B3、C2 和 P96 的物理目标、差分与求解配置保留。此次资源全为 CPU，GPU·h 为 0。
"""
    final_note('GO_STOP_Decision',msg)
    note(442,'GO_STOP_Decision',msg)
    final_note('Compute_Cost_Summary',f"""# P442 计算资源

{len(rows)} 个均衡完整 P96 调用累计 {total_cpu:.2f} 进程及已计入子过程 CPU 核秒，每次调用墙钟相加为 {sum(r['wall_s'] for r in rows):.2f} 秒。并行运行时墙钟求和不同于任务总体耗时。另有 P440 失效配置，以及启动、采集和本地 micro 成本，未计入配对核秒。配对终态统计 {dict(status)}。GPU·h 为 0。

三次完成的池冷启动墙钟分别为 {', '.join(f'{s:.2f}' for s in startup)} 秒。首个任务只作暖冷标识，{len(cold)} 个冷任务的最短与最长墙钟为 {min(cold):.3f} 和 {max(cold):.3f} 秒，其中包含不同输入复杂度。分臂 P50/P95、核秒、RSS 和物理评价次数见配对结果。固定四核的汇总吞吐不能作为单晶体加速，进程 RSS 峰值也不能作为单个扰动数组内存。
""")
    final_note('Algorithm_Changes',"""# P442 实现变动

P439 复用扰动输入、结果和位置数组，同时复核 C/F 布局与事务事件路径。P440 复用每线程内核与队列，按原始扰动索引收集并在完整结果后提交原差分。P441 加入无乘加收缩的外围 C 函数，以及按原运算顺序复用度量不变量的实现。所有代码在本实验目录独立保存。

P406 已冻结源码以 SHA 验证后只读加载。底层归约、差分变量顺序、原始步长、物理目标、预算、停止语义与 C2 保持原状态。没有更改历史权重、C2 推理器、CIF 或结论。
""")
    final_note('Thesis_Recommendation',f"""# 论文建议

保留第一创新点 C2 和第二创新点原始 B3。论文的正式独立证据继续引用 P406 的 58 个持出组成与 P410 的联合系统评估。P438–P442 是冻结 B3 之上的执行效率增量验证。{preliminary}

开发 Profile 中 B3 Stage 2 求解仅占 {stage['share_pct']:.2f}%。Amdahl 模型预计 Stage 2 加速 2× 只降低整程墙钟 {stage['if_local_2x_pct']:.2f}%。该上限依赖样本、硬件和具体计时边界。GFN-FF 与 NequIP 的实测占比可用于解释本轮局部收益未必传到整程。不要用任何未具完全一致性的配置替代正式 B3。
""")
    warm=median(r['wall_s'] for r in rows if r['cold_job']=='False')
    main=f"""# P438–P442 B3 执行效率深化

**{decision}。** {preliminary}

| 证据 | 结果 |
| --- | --- |
| P438 Profile | 12 个组成，12/12 位级一致。冻结 Stage 2 求解占完整 P96 {stage['share_pct']:.2f}% |
| P439 内存/事件 | 48 对端到端，{sum(x['exact'] for x in w[1])}/48 完全一致 |
| P440 四核验证 | {len(h[0])} 次 BLAS1 完整 P96。BLAS4 单独保留段错误 |
| P441 AOT/度量 | {len(a[0])} 次完整 P96，{sum(x['exact'] for x in a[1])}/{len(a[1])} 对完全一致 |
| P442 独立确认 | {index[-1]['status']} |
| 资源 | {total_cpu:.2f} 核秒，已测暖任务中位数 {warm:.3f} 秒，0 GPU·h |

主要每臂正值表示降时，均为组成配对百分位 95% 区间。

| 候选 | Native 完整 P96 | Hard 完整 P96 | Native Stage 2 |
| --- | --- | --- | --- |
"""
    for r in ledger:
        pkey='P'+str(r['phase']);arm=r['arm']
        main+=f"| {arm} | {describe(pkey,arm,'native',effects)} | {describe(pkey,arm,'hard',effects)} | {describe(pkey,arm,'native',effects,'stage2_s')} |\n"
    main+='\n'+potential_mechanism
    main+="""
统计以组成去重，使用固定种子 438442 的 20,000 次 bootstrap。历史难度仅作分层。二次身份核查修正了初始组成显示字段误把结构 token 纳入元素计数的问题，12 个输入哈希、历史排除结果及试验顺序保持原记录。历史段错误、首次启动缺源码导入路径与回收记录均保留。

详细结论见 P442_GO_STOP_Decision.md。实验预注册、逐行记录、失败、源码、统计脚本、复现入口与哈希见本目录。
"""
    final_note('README',main)
    md(R/'README.md',main)
    return decision


if __name__=='__main__':
    result={'profile':profile_report,'workspace':workspace_report,'parallel':parallel_report,'aot':aot_report,
            'all':full_report}[sys.argv[1]]()
    if isinstance(result,str):
        print(result)
