"""Resume after interruption, keeping original batch receipts and the frozen CPU contract."""
from contextlib import contextmanager
import os
from pathlib import Path
import random
import signal
import socket
import subprocess
import sys
from time import monotonic, sleep

from common_s01 import OUT, MAN, dump, key, read, sha
from bench import ARMS, BASE, ABL, ordered, verify_frozen
from resource_suites import BrokerPool


@contextmanager
def cpu_broker(attempt):
    address = 'p386-' + key((str(OUT), os.getpid()))[:28]
    ready = attempt / 'broker_import.json'
    with (attempt / 'broker.log').open('x') as log:
        broker = subprocess.Popen([sys.executable, '-u', str(OUT/'src/cold_broker.py'), address,
                                   str(os.getpid()), str(ready)], stdin=subprocess.DEVNULL,
                                  stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    try:
        deadline = monotonic() + 480
        while not ready.is_file():
            if broker.poll() is not None or monotonic() > deadline:
                raise RuntimeError(f'CPU-only library preload failed, see {attempt}/broker.log')
            sleep(.2)
        assert read(ready)['gpu_initialized'] is False
        print('CPU library import seconds', read(ready)['library_import_s'], flush=True)
        yield address
    finally:
        if broker.poll() is None:
            try:
                with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as stream:
                    stream.connect('\0' + address)
                    stream.send(b'{"stop":true}')
                broker.wait(7)
            except (OSError, subprocess.TimeoutExpired):
                os.killpg(broker.pid, signal.SIGTERM)
                broker.wait(5)


def work_items(plan, cores):
    warm=[]
    for name in ('original', 'random', 'small_first', 'alternating', 'resource_mix'):
        arms=list(ARMS)
        random.Random(381 + sum(map(ord, name))).shuffle(arms)
        warm.extend((ordered(name, plan), BASE/f'warm__{name}__{arm}', arm, cores[:4], {}) for arm in arms)
    ablation=[]
    tape=ordered('alternating', plan)
    arms=['B7', *[f'A{i}' for i in range(1, 9)]]
    random.Random(384).shuffle(arms)
    ablation.extend((tape, ABL/f'ablation__mixed__{arm}', arm, cores[:4], {}) for arm in arms)
    for n in (2, 6):
        ablation.extend((tape, ABL/f'cpu__{n}__{arm}', arm, cores[:n], {}) for arm in ('B5', 'B7'))
    ablation.extend((tape, ABL/f'memory__8GiB__{arm}', arm, cores[:4], {'mem_limit_gib':8})
                    for arm in ('B1', 'B7'))
    workloads=(('small', sorted(plan, key=lambda r:r['n'])[:7]),
               ('large', sorted(plan, key=lambda r:-r['n'])[:7]),
               ('angle_proxy', sorted(plan, key=lambda r:-r['angle_proxy'])[:7]),
               ('slow_fail', sorted(plan, key=lambda r:(r['stratum']=='fast', -r['history_wall']))[:8]))
    for group, subset in workloads:
        ablation.extend((subset, ABL/f'workload__{group}__{arm}', arm, cores[:4], {}) for arm in ('B5', 'B7'))
    order=list(ARMS)
    random.Random(383).shuffle(order)
    cold=[(ordered('original', plan), BASE/f'cold__original__{arm}', arm, cores[:4], {}) for arm in order]
    return warm, ablation, cold


def unfinished(items, attempt):
    pending = []
    for item in items:
        tape, dest, arm, cores, kw = item
        if (dest/'batch.json').is_file():
            doc=read(dest/'batch.json')
            assert doc['final_completed'] == len(tape), dest
            assert sorted(x['case'] for x in doc['actual_results']) == sorted(x['case_id'] for x in tape), dest
            assert doc['cores'] == cores and (dest/'trace.json').is_file(), dest
            continue
        if dest.exists():
            saved=attempt/'interrupted'/dest.name
            saved.parent.mkdir(exist_ok=True)
            dest.rename(saved)
            print('Preserved partial batch', saved, flush=True)
        pending.append(item)
    return pending


def main():
    attempt=(OUT/'manifests/resume_runs'/sys.argv[1])
    attempt.mkdir(parents=True)
    assert os.environ.get('CUDA_VISIBLE_DEVICES') == ''
    for name, recorded in read(MAN/'execution_source_lock.json').items():
        assert sha(Path(name)) == recorded, name
    assert all(all(v.values()) for v in read(BASE/'frozen_correctness.json').values())
    plan=read(MAN/'benchmark_roster.json')
    affinity=read(MAN/'cpu_map.json')
    cores=affinity['active_slots']
    assert set(cores+[affinity['coordinator_hint']]) <= os.sched_getaffinity(0)
    os.sched_setaffinity(0, {affinity['coordinator_hint']})
    warm, ablation, cold=(unfinished(x,attempt) for x in work_items(plan,cores))
    dump(attempt/'pending.json', {'warm':[x[1].name for x in warm], 'resource':[x[1].name for x in ablation],
                                 'cold':[x[1].name for x in cold], 'gpu_h':0})
    print('pending warm/resource/cold', len(warm), len(ablation), len(cold), flush=True)
    with cpu_broker(attempt) as address:
        if warm or ablation:
            pool=BrokerPool(attempt/'shared_pool',cores[:4],6,address)
            try:
                report=pool.run(plan,attempt/'frozen_recheck','B0',cores[:4])
                checked=verify_frozen(plan,report)
                dump(attempt/'frozen_recheck.json',checked)
                assert all(all(v.values()) for v in checked.values())
                print(f'Worker recheck {len(checked)}/{len(plan)}',flush=True)
                for tape,dest,arm,cpus,kw in warm+ablation:
                    pool.run(tape,dest,arm,cpus,**kw)
            finally:
                pool.close()
        for tape,dest,arm,cpus,kw in cold:
            pool=BrokerPool(attempt/f'cold_pool_{arm}',cores[:4],6,address)
            try:
                pool.run(tape,dest,arm,cpus,**kw)
            finally:
                pool.close()
    print('Real warm, ablation, pressure, workload and cold batches landed',flush=True)


if __name__ == '__main__':
    main()
