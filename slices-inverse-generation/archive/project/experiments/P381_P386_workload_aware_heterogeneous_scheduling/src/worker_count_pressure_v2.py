"""Compare four and six actual worker processes with the same four execution cores."""
import os
from pathlib import Path

from bench import ABL, ordered, verify_frozen
from common_s01 import MAN, dump, read, sha
from resource_suites import BrokerPool
from resume_cpu_campaign import cpu_broker


def main():
    evidence=MAN/"worker_count_pressure_v2"
    evidence.mkdir()
    assert os.environ.get("CUDA_VISIBLE_DEVICES")==""
    for path,expected in read(MAN/"execution_source_lock.json").items():
        assert sha(Path(path))==expected,path
    affinity=read(MAN/"cpu_map.json")
    assert set(affinity["active_slots"]+[affinity["coordinator_hint"]]) <= os.sched_getaffinity(0)
    os.sched_setaffinity(0,{affinity["coordinator_hint"]})
    cores=affinity["active_slots"][:4]
    plan=read(MAN/"benchmark_roster.json")
    mix=ordered("alternating",plan)
    with cpu_broker(evidence) as address:
        for count,order in ((4,("B5","B7")),(6,("B7","B5"))):
            with_pool=BrokerPool(evidence/f"workers_{count}",cores,count,address)
            try:
                sanity=with_pool.run(plan,evidence/f"frozen_recheck_{count}","B0",cores)
                checks=verify_frozen(plan,sanity)
                dump(evidence/f"frozen_recheck_{count}.json",checks)
                assert all(all(x.values()) for x in checks.values())
                for arm in order:
                    r=with_pool.run(mix,ABL/f"worker__{count}__{arm}",arm,cores)
                    assert r["configured_workers"]==count and r["cores"]==cores
            finally:
                with_pool.close()


if __name__=="__main__":
    main()
