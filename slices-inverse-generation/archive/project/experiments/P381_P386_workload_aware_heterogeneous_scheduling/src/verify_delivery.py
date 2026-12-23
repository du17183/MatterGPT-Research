"""Validate the real phase receipts, artifacts, frozen backend and the experiment closure."""
import ast
from collections import Counter
from pathlib import Path
import re

from common_s01 import OUT,MAN,read,sha,csvrows

P=OUT/"P383_real_async_benchmark"


def main():
    request=(MAN/"user_protocol.md").read_text()
    required=set(re.findall(r"\bP386_[A-Za-z0-9_]+\.(?:csv|md)\b",request))
    assert len(required)==26
    assert all((OUT/x).is_file() for x in required),sorted(x for x in required if not (OUT/x).is_file())
    for name,val in read(MAN/"execution_source_lock.json").items():
        assert sha(Path(name))==val,name
    for name in ("prereg","m01_sidecar_prereg","cold_start_addendum","resume_after_interruption","worker_count_addendum","worker_count_fix"):
        for line in (MAN/f"{name}.sha256").read_text().splitlines():
            expected,file=line.split(maxsplit=1)
            assert sha(OUT/file)==expected
    p96=csvrows(P/"same_frozen_results.csv")
    assert p96 and all(x["disk_sha_ok"]=="True" for x in p96)
    s=csvrows(OUT/"P386_Scheduling_Trace.csv")
    assert sum(x["kind"]=="stage_start" and x["stage"]=="2" for x in s)>0
    assert len({(x["batch"],x["case"]) for x in s if x["kind"]=="finish"})==len(p96)
    actual=csvrows(OUT/"P386_Async_Benchmark_Results.csv")
    assert sum(map(lambda x:int(x["completed"]),actual))==len(p96)
    assert all(x["gpu_h"]=="0" for x in actual)
    for p in tuple((OUT/"src").glob("*.py"))+tuple((OUT/"P382_scheduler_implementation").glob("*.py")):
        ast.parse(p.read_text())
    n=read(OUT/"P386_final_report/decision_inputs.json")
    assert len(actual)==n["batches"], n
    assert Counter(x["split"] for x in actual)=={
        "warm":40, "cold":8, "ablation":9, "cpu":4, "memory":2, "workload":8, "worker":4}, n
    phase=csvrows(P/"phase_resource_contract.csv")
    assert len(phase)==len(actual) and all(x["status"]=="PASS" for x in phase)
    groups=Counter((x["split"],x["workload"]) for x in actual)
    assert len([x for x,n in groups.items() if x[0]=="warm" and n==8])==5
    rosters=read(MAN/"benchmark_roster.json")
    assert len(rosters)==len({x["composition"] for x in rosters})==12
    for row in actual:
        assert int(row["tasks"])==int(row["completed"]),row["directory"]
    assert all(x["status"]=="NOT_RUN" for x in csvrows(OUT/"P386_Independent_Confirmation.csv"))
    print("PASS",len(required),"named reports",len(p96),"real task receipts",Counter(x["split"] for x in actual))


if __name__=="__main__":
    main()
