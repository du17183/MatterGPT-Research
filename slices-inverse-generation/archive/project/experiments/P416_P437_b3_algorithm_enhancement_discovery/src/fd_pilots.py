"""Sequential pilot for B01–B08 and their declared controls."""
from pathlib import Path
from time import perf_counter
from resource import getrusage,RUSAGE_SELF
import gzip
import json
import traceback

import numpy as np
from registry import CASES,ROOT,write_csv
from workbench import Objective,contexts,equal,relative,solve_start,hash_array
from difference import policy

# arm, perturbation policy, backend. A1 is the scalar form of the candidate.
ARMS={
    1:[('A0','b3','original'),('A1','width','scalar'),('A2','width','original'),('A3','scaled','original'),('ablation','group','original')],
    2:[('A0','b3','original'),('A1','richardson','scalar'),('A2','richardson','original'),('A3','double_estimate','original'),('ablation','richardson_gated','original')],
    3:[('A0','b3','original'),('A1','ulp','scalar'),('A2','ulp','original'),('A3','scaled','original')],
    4:[('A0','b3','original'),('A1','central','scalar'),('A2','central','original'),('A3','simple_clipped_central','original')],
    5:[('A0','b3','original'),('A1','selective','scalar'),('A2','selective','original'),('A3','metric_central','original'),('ablation','central','original')],
    7:[('A0','b3','original'),('A1','evidence','scalar'),('A2','evidence','original'),('A3','fixed_evidence','original'),('ablation','uniform_2h','original')],
    8:[('A0','b3','original'),('A1','progressive','scalar'),('A2','progressive','original'),('A3','iteration_schedule','original'),('ablation','group','original')],
}


def paths(number):
    slug,_,title,*_=CASES[number-1]
    prefix=f'P{416+number}_B{number:02}'
    path=ROOT/f'{prefix}_{slug}'
    path.mkdir(exist_ok=True)
    (path/'raw').mkdir(exist_ok=True)
    return path,prefix,title


def write_case(number,rows,summary,extra):
    path,prefix,title=paths(number)
    slug,name,_,mechanism,refs,history,edit,kind,risk,benefit,cost,priority,status=CASES[number-1]
    write_csv(path/f'{prefix}_Results.csv',rows)
    with (path/'decision.json').open('x') as f:
        json.dump(summary,f,indent=2,allow_nan=False)
    (path/f'{prefix}_{title}.md').write_text(
        f'# {prefix} · {name}\n\n{mechanism}\n\n{extra}\n\n'
        f'冻结接口为 {edit}。风险为 {risk}。历史对照 `{history}`。文献 `{refs}` 解析见 P416 统一文献表。\n')
    (path/f'{prefix}_GO_STOP.md').write_text(f'# {summary["status"]}\n\n{summary["reason"]}\n')
    print(f'B{number:02}',summary['status'],summary['reason'],flush=True)


def covered(number):
    path,prefix,title=paths(number)
    ref={6:'N19/N20',15:'N14/N03',19:'N08'}[number]
    description={
        6:'历史 N19 已验证可逆二次幂缩放。一般对角 S 将原物理投影梯度容差变成逐坐标条件，SciPy 原生 pgtol 接口无法表达等价条件。未引入新的停止合同。',
        15:'误差加权割线拒收已在 P346 N14 真 P96 检查。阻尼/重置将换优化器逻辑；本轮没有可信误差界和一条未覆盖的参数无关策略。',
        19:'N08 已在固定支真目标验证复步并对照 P6。目标含模长、下限和具有跳变的截断。加入复数扩展没有解决 N08 已暴露的成本和分支问题。',
    }[number]
    write_case(number,[dict(arm='HISTORICAL',status='ALREADY_COVERED',history=ref,new_objective_calls=0)],
               dict(status='ALREADY_COVERED',reason=description),description)


def run_fd(number):
    path,prefix,title=paths(number)
    data=list(contexts())
    micro,errors=[],[]
    for row,t,q,lo,hi,states in data:
        for j,x in enumerate(states):
            ref=ROOT/'manifests/objective_states'/f'{row["case"]}_{j}.npz'
            with np.load(ref,allow_pickle=False) as rr:
                stable,analytic,cent,bg,f0=(rr[x] for x in ('stable','analytic','central','b3_grad','f'))
            for arm,name,backend in ARMS[number]:
                try:
                    fn=policy(name)
                    clocks=[]
                    for rep in range(3):
                        obj=Objective(q,backend)
                        start=perf_counter();f,g,meta=fn(obj,x,lo,hi,call=j*20);clocks.append(perf_counter()-start)
                    np.savez_compressed(path/'raw'/f'{row["case"]}_{j}_{arm}.npz',x=x,gradient=g,objective=f,
                                        **{k:v for k,v in meta.items() if isinstance(v,np.ndarray)})
                    micro.append(dict(level='OBJECTIVE_GRADIENT',case=row['case'],state=j,arm=arm,variant=name,backend=backend,
                        status='MEASURED',physical_calls=obj.used,objective_calls=obj.calls,objective_exact=equal(f,f0),gradient_exact=equal(g,bg),
                        analytic_rel_l2=relative(g[stable],analytic[stable]),center_rel_l2=relative(g[stable],cent[stable]),
                        reference_consistency=relative(analytic[stable],cent[stable]),hot_wall_s=float(np.median(clocks)),
                        objective_s=obj.wall,peak_rss_kib=getrusage(RUSAGE_SELF).ru_maxrss,refined=len(meta.get('refined',[])),
                        actual_replications=3,total_physical_including_replicates=obj.used*3))
                except Exception:
                    errors.append(dict(case=row['case'],arm=arm,state=j,trace=traceback.format_exc()))
                    micro.append(dict(level='OBJECTIVE_GRADIENT',case=row['case'],state=j,arm=arm,variant=name,backend=backend,status='EXCEPTION'))
    endpoint=[]
    for row,t,q,lo,hi,states in data:
        for arm,name,backend in ARMS[number]:
            try:
                r=solve_start(q,states[0],lo,hi,t['opts'],policy(name),backend)
                with gzip.open(path/'raw'/f'{row["case"]}_{arm}_trajectory.json.gz','wt') as out:
                    json.dump(r,out,allow_nan=False,default=lambda x:x.tolist())
                endpoint.append(dict(level='STAGE2_CAPPED',case=row['case'],arm=arm,variant=name,backend=backend,status='MEASURED',
                                     **{k:v for k,v in r.items() if k not in ('endpoint','gradient','events')}))
            except Exception:
                errors.append(dict(case=row['case'],arm=arm,trace=traceback.format_exc()))
                endpoint.append(dict(level='STAGE2_CAPPED',case=row['case'],arm=arm,variant=name,backend=backend,status='EXCEPTION'))
    write_csv(path/'raw'/'measurements.csv',micro+endpoint)
    if errors:(path/'raw'/'errors.json').write_text(json.dumps(errors,indent=2)+'\n')
    arms={a:[v for v in micro if v['arm']==a and v['status']=='MEASURED'] for a in ('A0','A2','A3')}
    metrics={a:float(np.median([r['analytic_rel_l2'] for r in x])) if x else None for a,x in arms.items()}
    endpoints={a:{r['case']:r for r in endpoint if r['arm']==a and r['status']=='MEASURED'} for a in ('A0','A2','A3')}
    complete=len(arms['A2'])==12 and len(arms['A0'])==12 and len(endpoints['A2'])==4 and len(endpoints['A0'])==4
    diff=[];warning=0;exact=0
    if complete:
        for key,new in endpoints['A2'].items():
            old=endpoints['A0'][key]
            diff.append((new['f_end']-old['f_end'])/max(abs(old['f_end']),1e-30))
            warning+=int(new['warnflag']==0)-int(old['warnflag']==0)
            exact+=int(new['trajectory_sha']==old['trajectory_sha'])
    reduction=1-metrics['A2']/max(metrics['A0'],1e-30) if complete else None
    eligible=bool(complete and reduction>=.2 and max(diff)<=.01 and warning>=0
                  and metrics['A2']<=metrics['A3'])
    if complete:
        reason=f'候选中位解析梯度误差变化为 {100*reduction:+.2f}%（正号为降低），4 个等预算端点最大目标相对退化 {max(diff)*100:+.2f}%，合格终止数之差 {warning:+d}。最强简单臂中位误差 {metrics["A3"]:.3g}，组合 {metrics["A2"]:.3g}。'
    else:
        reason=f'真实目标实验缺失，错误记录 {len(errors)} 项。'
    write_case(number,micro+endpoint,dict(status='CONDITIONAL_GO' if eligible else 'STOP' if complete else 'INCONCLUSIVE',
              reason=reason,eligible=eligible,median_relative_l2=metrics,accuracy_gain=reduction,
              worst_end_delta=max(diff) if diff else None,trajectory_matches=exact),
              '4 个 P338 开发真实目标，每目标准备初始、中期和末端共 3 个位置。主误差对解析分支内导数，另保留同状态高阶差分与误差不确定性；碰到分支切换的轴单列。所有替代梯度计入实际试探点评价，一次 FG 预留整数上界。Stage 2 结果有数值末端但没有完成 P96 或 CIF。')


if __name__=='__main__':
    import sys
    numbers=list(map(int,sys.argv[1:])) or range(1,9)
    for n in numbers:
        (covered if n in (6,15,19) else run_fd)(n)
