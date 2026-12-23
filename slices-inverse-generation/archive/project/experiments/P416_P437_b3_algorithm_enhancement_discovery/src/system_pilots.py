"""Run one candidate at a time on the sealed P96 contexts."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from statistics import median
from threading import local
from time import perf_counter,process_time
from resource import getrusage,RUSAGE_SELF
from math import fsum
import ctypes
import json
import os
import subprocess
import sys

import numpy as np
import scipy
from threadpoolctl import threadpool_info,threadpool_limits
from fd_pilots import paths,write_case,covered
from workbench import Objective,ROOT,b3,contexts,equal,hash_array,points,steps
from systems import sparse_guard,terms_for_row,exact_sum,left_sum,socket_cores,gather_perturbations


def time_it(func,repeat=5):
    values=[]; cpus=[]
    for _ in range(repeat):
        time=perf_counter(); cpu=process_time();result=func();values.append(perf_counter()-time);cpus.append(process_time()-cpu)
    return result,median(values),median(cpus)


def inputs():
    for row,t,q,lo,hi,states in contexts():
        for j,x in enumerate(states):
            sh=steps(x,lo,hi,1e-8)
            p=points(x,sh,np.arange(len(x)))
            yield dict(case=row['case'],state=j,n=len(x)),t,q,x,p,sh-x


def guard():
    rows=[]
    for meta,t,q,x,pts,dx in inputs():
        base=q.native(x); ref=q.evaluate(pts,'original'); damaged=q.evaluate(pts,'numpy')
        n=len(pts);m0=np.argsort(abs(ref-base),kind='stable')
        subset=np.unique([0,n-1,m0[0],m0[-1]])
        random=np.sort(np.random.default_rng(425).choice(n,len(subset),replace=False))
        for fault,imp in [('clean',ref),('natural_numpy',damaged),('anchor1ULP',ref.copy()),('off_anchor1ULP',ref.copy()),('NaN',ref.copy())]:
            off=next(i for i in range(n) if i not in subset)
            if fault=='anchor1ULP':imp[subset[0]]=np.nextafter(imp[subset[0]],np.inf)
            if fault=='off_anchor1ULP':imp[off]=np.nextafter(imp[off],np.inf)
            if fault=='NaN':imp[off]=np.nan
            corrupt=not equal(imp,ref)
            for arm,ids in [('A0',None),('A1',np.arange(n)),('A2',subset),('A3',random)]:
                def eval_guard():
                    if ids is None:return imp,n+1,'UNGUARDED'
                    return sparse_guard(q,x,pts,ref,imp,ids,4*n+4)
                (out,calls,flag),wall,cpu=time_it(eval_guard,3)
                rows.append(dict(**meta,level='FAULT_INJECTION',arm=arm,fault=fault,corrupt=corrupt,flag=flag,
                                 detected=flag=='SCALAR_REPLAY',recovered_equal=equal(out,ref),physical_calls=calls,
                                 objective_exact=equal(out,ref),hot_wall_s=wall,cpu_seconds=cpu,peak_rss_kib=getrusage(RUSAGE_SELF).ru_maxrss))
        short=sparse_guard(q,x,pts,ref,ref,subset,n+1+len(subset)+n-1)
        assert short==(None,0,'RESERVATION_REJECT')
    alt=[r for r in rows if r['arm']=='A2']; corrupt=[r for r in alt if r['corrupt']]
    nat=[r for r in corrupt if r['fault']=='natural_numpy']
    return rows,dict(status='ENGINEERING_ONLY',eligible=False,detected=sum(r['detected'] for r in corrupt),faults=len(corrupt),
                     reason=f'定向守卫捕获 {sum(r["detected"] for r in corrupt)}/{len(corrupt)} 个真实或注入偏差，普通 NumPy 暴露的有误状态中捕获 {sum(r["detected"] for r in nat)}/{len(nat)}。可确定绕开抽查的错误仍存在。完整预算预留失败时零调用，原 B3 无自然故障观测。'), 'A1 全量标量复核，A3 同样数量的固定随机哨兵。故障体使用 P96 真实目标向量和单 ULP/NaN 注入。局部工时仅计检查而非整程。'


def reduction():
    rows=[]
    for meta,t,q,x,pts,dx in inputs():
        terms=terms_for_row(q,x)
        original=q.native(x)
        fref=exact_sum(terms)
        perm=np.random.default_rng(426).permutation(len(terms))
        schedules=[('native',None),('as_is',np.arange(len(terms))),('reverse',np.arange(len(terms))[::-1]),('shuffle',perm)]
        for schedule,i in schedules:
            if schedule=='native':continue
            ar=[terms[j] for j in i]
            for arm,func,part in [('A0',left_sum,1),('A1',lambda a:exact_sum(a,1),1),('A2',lambda a:exact_sum(a,4),4),('A3',fsum,1)]:
                result,wall,cpu=time_it(lambda:func(ar))
                rows.append(dict(**meta,level='REAL_OBJECTIVE_TERM_REDUCTION',arm=arm,order=schedule,partitions=part,
                               term_count=len(ar),reference_native=original,value=result,objective_exact=equal(result,original),
                               exact_rounded=equal(result,fref),error_rounded=abs(result-fref),hot_wall_s=wall,cpu_seconds=cpu,
                               physical_calls=0,peak_rss_kib=getrusage(RUSAGE_SELF).ru_maxrss))
    a=[v for v in rows if v['arm']=='A2'];native=sum(v['objective_exact'] for v in a)
    return rows,dict(status='ENGINEERING_ONLY',eligible=False,partition_exact=sum(v['exact_rounded'] for v in a),
          reason=f'整数超累加器在全部 {len(a)} 个真实求和/排列观测中一次舍入相同，与原目标 FP64 左折叠逐位相同为 {native}/{len(a)}。相对内置 fsum 的中位局部时间比 {median(r["hot_wall_s"] for r in a)/median(r["hot_wall_s"] for r in rows if r["arm"]=="A3"):.1f}×。'), '真正的项来自冻结 P96 的几何和分支。项物化与原目标值分别记账，原生目标重算只用于外部参照。超累加器用于对照算术，未改写 B3。'


def parallel(number):
    all_data=list(inputs()); rows=[]
    cores=socket_cores()[:4]
    original=os.sched_getaffinity(0)
    if number==13:
        cases=[v for v in all_data if v[0]['state']==0]
    try:
        for n in (1,2,4):
            if n>len(cores):continue
            os.sched_setaffinity(0,set(cores[:n]))
            with ThreadPoolExecutor(n) as pool:
                if number==13:
                    bunch=[(a[2],a[4]) for a in cases]
                    expected=[q.evaluate(p,'original') for q,p in bunch]
                    tls=local()
                    tasks=[(j,ids) for j,(q,p) in enumerate(bunch) for ids in np.array_split(np.arange(len(p)),max(1,n)) if len(ids)]
                    interleave=sorted(tasks,key=lambda pair:(int(pair[1][0]),pair[0]))
                    for arm,fn in [('A0',lambda:[q.evaluate(p,'original') for q,p in bunch]),
                                   ('A1',lambda:gather_perturbations(pool,bunch,tasks,'ordered_wait',tls)[0]),
                                   ('A2',lambda:gather_perturbations(pool,bunch,interleave,'completed',tls)[0]),
                                   ('A3',lambda:list(pool.map(lambda v:v[0].evaluate(v[1],'original'),bunch)))]:
                        result,wall,cpu=time_it(fn)
                        rows.append(dict(level='MULTI_STRUCTURE_FG',case='four_contexts',state=0,arm=arm,
                                         cores=n,affinity=';'.join(map(str,cores[:n])),structures=len(bunch),hot_wall_s=wall,cpu_seconds=cpu,
                                         objective_exact=all(equal(x,y) for x,y in zip(result,expected)),
                                         physical_calls=sum(len(p) for _,p in bunch),peak_rss_kib=getrusage(RUSAGE_SELF).ru_maxrss))
                    continue
                for meta,t,q,x,pts,dx in all_data:
                    ref=q.evaluate(pts,'original')
                    parts=[(0,i) for i in np.array_split(np.arange(len(pts)),n*2) if len(i)]
                    zipped=[(q,pts)]
                    tls=local()
                    if number==11:
                        actual=terms_for_row(q,x)
                        head=lambda i: (i,left_sum(i))
                        def tree():
                            # Fixed partition leaves and fixed final merge order.
                            leaves=[p[1] for p in pool.map(head,np.array_split(actual,n))]
                            return left_sum(leaves)
                        arms=[('A0',lambda:q.evaluate(pts,'original')),('A1',lambda:np.array([tree()])),
                              ('A2',lambda:gather_perturbations(pool,zipped,parts,'ordered_wait',tls)[0][0]),
                              ('A3',lambda:gather_perturbations(pool,zipped,parts,'completed',tls)[0][0])]
                    else:
                        def wrong_order():
                            _,events=gather_perturbations(pool,zipped,list(reversed(parts)),'ordered_wait',tls)
                            return np.concatenate([v for ci,ids,v in events])
                        arms=[('A0',lambda:q.evaluate(pts,'original')),('A1',wrong_order),
                              ('A2',lambda:gather_perturbations(pool,zipped,parts,'completed',tls)[0][0]),
                              ('A3',lambda:gather_perturbations(pool,zipped,parts,'ordered_wait',tls)[0][0])]
                    for arm,fn in arms:
                        result,wall,cpu=time_it(fn,3)
                        if number==11 and arm=='A1':exact=equal(result,[left_sum(actual)]);calls=0;level='TERM_TREE'
                        else:exact=equal(result,ref);calls=len(pts);level='PERTURBATION_ROWS'
                        rows.append(dict(**meta,level=level,arm=arm,cores=n,affinity=';'.join(map(str,cores[:n])),
                                         objective_exact=exact,gradient_exact=exact if level!='TERM_TREE' else None,
                                         physical_calls=calls,hot_wall_s=wall,cpu_seconds=cpu,
                                         peak_rss_kib=getrusage(RUSAGE_SELF).ru_maxrss))
    finally:os.sched_setaffinity(0,original)
    comparisons=[r for r in rows if r['arm']=='A2' and r['cores']==max(w['cores'] for w in rows)]
    base=[r for r in rows if r['arm']=='A3' and r['cores']==max(w['cores'] for w in rows)]
    speed=1-median(r['hot_wall_s'] for r in comparisons)/median(r['hot_wall_s'] for r in base)
    exact=all(v['objective_exact'] for v in comparisons)
    need=bool(exact and speed>=.15)
    return rows,dict(status='CONDITIONAL_GO' if need else 'ENGINEERING_ONLY' if exact else 'STOP',eligible=need,
                   micro_gain=speed,reason=f'相对同核数简单 A3 的局部中位降时 {speed*100:+.2f}%，按原索引回填逐位一致 {sum(v["objective_exact"] for v in comparisons)}/{len(comparisons)}。核与同进程线程限额见结果。'), '分区、线程池创建摊销及完成顺序均与单物理目标分开。指标为真实梯度或物理项局部微基准，不折算完整 CIF/min。'


def line_search():
    rows=[]
    def trace_hash(x):
        return sha256(f"{x.shape}|{x.dtype}|".encode()+x.tobytes()).hexdigest()
    for row,t,q,lo,hi,states in contexts():
        accepted=t['iterates']
        log=t['reverse_communication']
        events=[x['x'] for x in log if x['task']=='(3, 302)']
        wanted_index={v:i for i,v in enumerate(events)}
        for j,(old,cur) in enumerate(zip(accepted,accepted[1:])):
            x=np.asarray(cur);s=x-np.asarray(old)
            current=wanted_index.get(trace_hash(x))
            if current is None or current+1>=len(events):continue
            actual=events[current+1]
            for arm,proposal in [('A1',[.5,1.]),('A2',[.5,1.,2.]),('A3',[1.])]:
                pts=[np.clip(x+a*s,lo,hi) for a in proposal]
                paid=sorted({trace_hash(p) for p in pts}- {trace_hash(x)})
                rows.append(dict(level='AUTHENTIC_REQUEST_TRACE',case=row['case'],arm=arm,iteration=j,
                                 exact_next_hit=actual in paid,speculative_points=len(paid),new_objective_calls=0,
                                 actual_next_sha=actual,proposed=';'.join(paid)))
        # Evaluate a representative prediction on the real objective and save its time separately.
        x=states[1];p=np.clip(x+.5*(x-states[0]),lo,hi)
        y,wall,cpu=time_it(lambda:q.evaluate(np.array([p]),'original'),3)
        rows.append(dict(level='REPRESENTATIVE_REAL_OBJECTIVE',case=row['case'],arm='A2',physical_calls=3,
                         speculative_points=1,energy=float(y[0]),hot_wall_s=wall,cpu_seconds=cpu))
    a=[r for r in rows if r['arm']=='A2' and r['level']=='AUTHENTIC_REQUEST_TRACE'];hits=sum(r['exact_next_hit'] for r in a)
    return rows,dict(status='STOP' if a and hits==0 else 'INCONCLUSIVE',eligible=False,reason=f'旧开发请求中的下一真实 FG，逐位命中 {hits}/{len(a)}。候选点在全部采样上额外提出 {sum(r["speculative_points"] for r in a)} 个，重放账单与真实单点微测分开。'), '只测试投影割线候选点的逐位缓存命中。不会以提前计算未经 SciPy 请求的点作为原线路的接受条件。'


def kernels(number):
    from ordered_kernels import OrderedMetric,compile_aot,load_aot
    rows=[];compile_s=None;load_s=None
    if number==17:
        compile_s=compile_aot(); t=perf_counter(); load_aot();load_s=perf_counter()-t
    modes={16:[('A1','gather'),('A2','numpy'),('A3','loop')],17:[('A1','aot'),('A2','aot'),('A3','numpy')],
              18:[('A1','naive32'),('A2','compress'),('A3','numpy')]}[number]
    for meta,t,q,x,pts,dx in inputs():
        reference=q.evaluate(pts,'original'); f=q.native(x)
        base_g=(reference-f)/dx
        for arm,label in [('A0','frozen')]+modes:
            if label=='frozen':me=q
            else:me=OrderedMetric(q.c,label)
            def call():
                if number==17 and arm=='A1':return me.metric(pts)
                return me.evaluate(pts,'original')
            ts=perf_counter(); cold=call();cold_s=perf_counter()-ts
            result,wall,cpu=time_it(call,9)
            units='METRIC_ONLY' if number==17 and arm=='A1' else 'PERTURBATION_ROWS'
            if units=='METRIC_ONLY':
                exact=equal(result,OrderedMetric(q.c,'loop').metric(pts));grad=None
            else:
                exact=equal(result,reference); grad=equal((result-f)/dx,base_g)
            rows.append(dict(**meta,level=units,arm=arm,variant=label,objective_exact=exact,gradient_exact=grad,
                             physical_calls=len(pts) if grad is not None else 0,hot_wall_s=wall,cpu_seconds=cpu,
                             cold_wall_s=cold_s,compilation_s=compile_s,library_load_s=load_s,
                             estimated_working_bytes=me.tr.get('working_array_estimated_bytes'),
                             static_transform_bytes=(me.small_U.nbytes if label=='compress' and me.small_U is not None else q.c.U.nbytes),
                             peak_rss_kib=getrusage(RUSAGE_SELF).ru_maxrss))
    a=[r for r in rows if r['arm']=='A2']; b=[r for r in rows if r['arm']=='A3']; base=[r for r in rows if r['arm']=='A0']
    reduction=1-median(r['hot_wall_s'] for r in a)/min(median(r['hot_wall_s'] for r in b),median(r['hot_wall_s'] for r in base))
    exact=all(r['objective_exact'] and r['gradient_exact'] for r in a)
    eligible=bool(exact and reduction>=.15)
    return rows,dict(status='CONDITIONAL_GO' if eligible else 'ENGINEERING_ONLY' if exact else 'STOP',eligible=eligible,
                     micro_gain=reduction,reason=f'{sum(r["objective_exact"] and r["gradient_exact"] for r in a)}/{len(a)} 状态目标和梯度逐位一致，相对对照最快配置中位局部降时 {reduction*100:+.2f}%。'), 'B16 向量化精确常量与度量转换。B17 使用严格 x86-64 编译、保持两次乘法，并复用物理目标。B18 只允许原值可恢复的表示成功进入压缩臂，朴素低精度单列。冷、热及编译开销各自保留。'


def portability():
    outputs=[]
    runtime=Path('/proc/cpuinfo').read_text().split('\n\n')[0]
    lib=ctypes.CDLL(None); lib.fegetround.restype=ctypes.c_int
    selected=lib.fegetround()
    assert selected==0,selected
    fingerprint=dict(python=sys.version,numpy=np.__version__,scipy=scipy.__version__,BLAS=threadpool_info(),
                     affinity=sorted(os.sched_getaffinity(0)),cpuinfo=runtime,
                     compiler=subprocess.check_output(['gcc','--version'],text=True).splitlines()[0],rounding=selected)
    path,_,_=paths(20)
    (path/'raw'/'host_contract.json').write_text(json.dumps(fingerprint,indent=2)+'\n')
    for meta,t,q,x,pts,dx in inputs():
        ref=q.evaluate(pts,'original')
        for n in (1,2,4):
            with threadpool_limits(n,'blas'):
                r,wall,cpu=time_it(lambda:q.evaluate(pts,'original'),3)
                outputs.append(dict(**meta,level='SAME_HOST_SOFTWARE',arm=f'BLAS{n}',objective_exact=equal(r,ref),
                                    physical_calls=len(pts),hot_wall_s=wall,cpu_seconds=cpu,rounding=selected,
                                    observed_threads=';'.join(str(x['num_threads']) for x in threadpool_info() if x['user_api']=='blas')))
    # libc enumerations are x86-64 glibc here. Check an incompatible mode
    # and restore it before any floating-point work.
    if lib.fesetround(0x400)!=0:raise RuntimeError('rounding probe not available')
    try:outside=lib.fegetround()!=selected
    finally:
        if lib.fesetround(selected)!=0:raise RuntimeError('cannot restore rounding mode')
    outputs.append(dict(level='COMPATIBILITY_PREFLIGHT',case='local_fenv',arm='FE_DOWNWARD',status='REJECTED' if outside else 'UNEXPECTED_PASS',physical_calls=0))
    agree=sum(r.get('objective_exact',False) for r in outputs)
    return outputs,dict(status='ENGINEERING_ONLY',eligible=False,reason=f'同一架构的 BLAS 1/2/4 线程设置下逐位一致 {agree}/{len(outputs)-1}。不兼容舍入模式的拒绝检查为 {outside}。未运行第二种 CPU 架构、SciPy 版本或跨平台完整 CIF。'), '环境指纹与同机实验定义本轮验证边界。拒绝策略只声明在清单外回退或停止，未测试的路径不赋予可复现保证。'


def main():
    targets=list(map(int,sys.argv[1:])) or range(9,21)
    fixed=socket_cores()[:4]
    os.sched_setaffinity(0,set(fixed))
    for number in targets:
        path,_,_=paths(number)
        try:
            if number in (15,19):covered(number);continue
            if number==9:r,d,x=guard()
            elif number==10:r,d,x=reduction()
            elif number in (11,12,13):r,d,x=parallel(number)
            elif number==14:r,d,x=line_search()
            elif number in (16,17,18):r,d,x=kernels(number)
            elif number==20:r,d,x=portability()
            write_case(number,r,d,x)
        except Exception as ex:
            import traceback
            (path/'raw'/'error.txt').write_text(traceback.format_exc())
            write_case(number,[dict(level='ERROR',status='EXCEPTION',error=repr(ex))],
                       dict(status='INCONCLUSIVE',eligible=False,reason=f'CPU 首检异常 {ex!r}。'),
                       '完整调用堆栈见本方向 raw/error.txt。')


if __name__=='__main__':main()
