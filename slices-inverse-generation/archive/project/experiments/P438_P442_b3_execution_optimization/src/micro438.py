"""Warm local rehearsals on Stage 2 states collected from the P438 full-route pilot."""
import argparse
from collections import Counter
import faulthandler
import gzip
import json
import os
from pathlib import Path
from resource import getrusage, RUSAGE_SELF
from statistics import median
from time import perf_counter_ns, process_time_ns
import tracemalloc
from unittest.mock import patch

from common438 import R, key, put, read, table
from worker438 import mirror_setup, rss_current

restore = mirror_setup()
import numpy as np
from threadpoolctl import threadpool_info, threadpool_limits
from execution438 import Engine, IndexedKernel, Kernel, StrictMetric, compile_aot, load_aot
from objective_budget_validated import Context, steps, BudgetController, BudgetStop
restore()


def pin(cores):
    for thread in Path('/proc/self/task').iterdir():
        try:
            os.sched_setaffinity(int(thread.name), cores)
        except ProcessLookupError:
            pass


def bit(a):
    return np.ascontiguousarray(a, dtype=np.float64).view(np.uint64)


def fg(engine, q, x, lo, hi, e):
    times = []
    t = perf_counter_ns()
    shift = steps(x, lo, hi, e)
    times.append(perf_counter_ns() - t)
    idx = np.arange(len(x))
    t = perf_counter_ns()
    z = q.native(x)
    times.append(perf_counter_ns() - t)
    t = perf_counter_ns()
    pts = engine.points(x, shift, idx)
    result = engine.result(x)
    times.append(perf_counter_ns() - t)
    t = perf_counter_ns()
    y = q.evaluate(pts, 'original')
    times.append(perf_counter_ns() - t)
    t = perf_counter_ns()
    engine.scatter(result, idx, y)
    g = engine.gradient(result, z, shift - x)
    times.append(perf_counter_ns() - t)
    return np.asarray(z), y.copy(), g.copy(), times


def run_cell(ctx, x, opts, arm, cores, blas, repeat):
    pin(cores)
    lo, hi = np.asarray(opts['bounds']).T
    engine = Engine(arm, {'cores': cores})
    q = engine.kernel(ctx)
    vv = []
    with threadpool_limits(limits=blas, user_api='blas'):
        begin = perf_counter_ns()
        q.begin()
        ref = fg(engine, q, x, lo, hi, opts['epsilon'])
        cold_ms = (perf_counter_ns() - begin) / 1e6
        r0 = rss_current()
        for i in range(repeat):
            t, c = perf_counter_ns(), process_time_ns()
            value = fg(engine, q, x, lo, hi, opts['epsilon'])
            vv.append(((perf_counter_ns()-t)/1e6, (process_time_ns()-c)/1e6,
                        *[t/1e6 for t in value[3]]))
            assert all(np.array_equal(bit(a), bit(b)) for a, b in zip(ref[:3], value[:3]))
        tracemalloc.start()
        try:
            fg(engine, q, x, lo, hi, opts['epsilon'])
            _, tracemalloc_peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        busy = threadpool_info()
    counts = vars(q.interaction).copy() if isinstance(q, IndexedKernel) else {}
    if isinstance(q, IndexedKernel):
        q.close()
    factor_bytes = (q.metrics.nbytes+q.periodic.nbytes if isinstance(q, StrictMetric) and q.metrics is not None else 0)
    d = len(x)
    vals = dict(zip(('local_fg_ms','process_cpu_ms','steps_ms','scalar_F_ms','rows_and_result_ms','ordered_batch_ms','scatter_gradient_ms'), map(median,zip(*vv))))
    return ref[:3], dict(arm=arm, cores=len(cores), blas_threads=blas, platform_blas=str(busy),
        fg_p95_ms=float(np.quantile(np.array(vv)[:,0],.95)), cold_local_ms=cold_ms,
        warm_repeats=repeat, dimensions=d, edges=len(ctx.U), physical_rows_per_fg=d+1,
        measured_rows=(repeat+2)*(d+1), tracemalloc_peak_bytes=tracemalloc_peak,
        numpy_working_bound_bytes=q.tr['workspace_bound_bytes'],
        persistent_alloc_bytes=engine.bytes+(0 if engine.values is None else engine.values.nbytes)+factor_bytes,
        min_required_to_copy_bytes=d*d*8, extra_trial_copy_bytes=0, workspace_reuses=engine.reuses,
        rss_before_kib=r0, rss_after_kib=rss_current(), process_lifetime_peak_rss_kib=getrusage(RUSAGE_SELF).ru_maxrss,
        strict_metric_hits=q.hits if isinstance(q,StrictMetric) else None, **vals, **counts)


def test_failure(ctx, x, opts, cores):
    pin(cores)
    lo, hi = np.asarray(opts['bounds']).T
    ee = Engine('workspace', {'cores': cores})
    shifts = steps(x,lo,hi,opts['epsilon'])
    ids = np.arange(len(x))
    first = ee.points(x, shifts, ids).copy()
    second = ee.points(x, 2 * shifts - x, ids)
    assert np.array_equal(first[np.arange(len(x)),ids], shifts)
    assert np.array_equal(second[np.arange(len(x)),ids], 2*shifts-x)
    out = {}
    for arm in ('original', 'budget_reuse'):
        ctrl = Engine(arm, {'cores': cores}).controller(len(x)+1)
        try:
            ctrl.reserve(len(x)+2)
        except BudgetStop:
            pass
        else:
            raise AssertionError('must deny incomplete FG')
        assert ctrl.used == ctrl.reserved == 0
        ctrl.reserve(len(x)+1)
        ctrl.start(1)
        ctrl.complete()
        ctrl.start(len(x), batch=True, perturbation=True)
        kernel = IndexedKernel(ctx, Engine('async', {'cores': cores}))
        try:
            with patch.object(Kernel,'batch', side_effect=RuntimeError('injected block failure')):
                kernel.batch(first)
        except RuntimeError as ex:
            assert str(ex) == 'injected block failure'
            ctrl.complete(len(x), uncertain=True)
        else:
            raise AssertionError('returned partial output')
        finally:
            kernel.close()
        ctrl.end(False)
        out[arm] = {'events':ctrl.events, 'counts':BudgetController.recover(ctrl.events),
                    'partial_return':False, 'executor_drained':True}
    assert out['original'] == out['budget_reuse']
    assert out['original']['counts']['uncertain_executed_rows'] == len(x)
    put(R/'raw/micro/fail_closed.json',out)


def main(phase):
    inputs = []
    for p in sorted((R/'raw/P438').glob('*/native_profile*/context_*.json.gz')):
        with gzip.open(p,'rt') as f:
            row = json.load(f)
        args = row['args']
        for j in (2,5,6,15,20):
            args[j] = np.asarray(args[j], dtype=np.float64)
        inputs.append((p,Context(args,row['opts']),row))
    assert len(inputs) >= 8
    path=R/'raw/micro'
    path.mkdir(parents=True, exist_ok=True)
    cores=read(R/'manifests/resources.json')['cpus']
    if phase=='aot':
        compile_aot()
        _, seconds = load_aot()
        put(path/'cold_library.json', {'aot_load_s':seconds})
    if phase=='parallel':
        grid=[('original',1,1), *[('original',n,n) for n in (2,4,8)],
              *[(a,n,1) for n in (2,4,8) for a in ('sync','async','dynamic')]]
        inputs=sorted(inputs,key=lambda t:len(t[1].U)*t[1].d)[::max(1,len(inputs)//4)][:4]
    else:
        names=('original','points_reuse','result_reuse','workspace','budget_reuse','fortran') if phase=='workspace' else (
            'original','aot_rows','aot_scatter','aot_gradient','aot_all','metric_history','strict_metric','strict_workspace')
        grid=[(a,1,1) for a in names]
    rows=[]
    for p,ctx,row in inputs:
        receipt=read(p.parent/'receipt.json')
        for i,state in enumerate((row['states'] or [row['x0']])[:2]):
            x=np.array(state,dtype=np.float64)
            ref,result=run_cell(ctx,x,row['opts'],'original',[cores[4]],1,12)
            cells={}
            # Fixed hash ordering on each case with an initial original correctness reference.
            for arm,n,blas in sorted(grid,key=lambda t:key(receipt['case']+'|'+str(i)+'|'+repr(t))):
                if phase!='parallel':
                    cpus=[cores[4]]
                else:
                    cpus=cores[:n]
                values,summary=run_cell(ctx,x,row['opts'],arm,cpus,blas,12)
                flags=[bool(np.array_equal(bit(a), bit(b))) for a,b in zip(ref,values)]
                delta=np.abs(values[2]-ref[2])
                rows.append(dict(case=receipt['case'],state=i,source=str(p.relative_to(R)),
                    scalar_exact=flags[0],batch_values_exact=flags[1],gradient_exact=flags[2],
                    gradient_max_delta=float(delta.max(initial=0.)),**summary))
                cells[str((arm,n,blas))]=np.r_[values[0],values[1],values[2]]
            np.savez_compressed(path/f'{phase}_{p.parent.parent.name}_{i}.npz', **cells)
    table(path/f'{phase}.csv',rows)
    if phase=='parallel':
        p,c,row=inputs[0]
        test_failure(c,np.array(row['states'][0],dtype=np.float64),row['opts'],cores[:4])
    print(phase,len(rows),Counter((r['arm'],r['gradient_exact']) for r in rows),flush=True)


if __name__ == '__main__':
    faulthandler.enable()
    parser=argparse.ArgumentParser()
    parser.add_argument('phase',choices=('workspace','parallel','aot'))
    main(parser.parse_args().phase)
