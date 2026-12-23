"""Audit prespecified replays of Q while retaining the original result."""
import json
from pathlib import Path
from statistics import median

from audit import compare_block


RAW=Path(__file__).resolve().parents[1]/"raw"
RUNS=("cost","q-replay1","q-replay2")
ARMS=("fenced","shared","cost")


def pressure(row):
    cpu=row.get("cpu_pressure") or ""
    for part in cpu.splitlines()[0].split() if cpu else ():
        if part.startswith("avg10="):
            return float(part.split("=",1)[1])
    return None


def samples(run, arm):
    file=RAW/f"{run}-telemetry.jsonl"
    if not file.exists():
        return None
    clock=json.loads((RAW/f"{run}-q-{arm}/runtime.json").read_bytes())
    rows=[json.loads(line) for line in file.read_text().splitlines()]
    active=[row for row in rows if clock["start"]<=row["at"]<=clock["end"]]
    loads=[value for row in active if (value:=pressure(row)) is not None]
    readings=[float(v)/1e6 for row in active for core,v in row["cpu_khz"].items()
              if int(core)<=10 and v is not None]
    gpu=[row["gpu_temp_power_clock_usage_memory"].split(",") for row in active
         if row["gpu_temp_power_clock_usage_memory"]]
    temp=[float(x[0]) for x in gpu if x[0].strip().replace(".", "", 1).isdigit()]
    return dict(samples=len(active),cpu_pressure_avg10_peak=max(loads,default=None),
                p_core_median_ghz=median(readings) if readings else None,
                gpu_temp_max_c=max(temp,default=None))


def main():
    paths={f"{phase}/{arm}":RAW/f"{phase}-q-{arm}" for phase in RUNS for arm in ARMS}
    if not all((path/"startup_schedule.json").is_file() for path in paths.values()):
        return
    result=compare_block(paths,"cost/shared",12,3,-100)
    summary={}
    for run in RUNS:
        arms={}
        for arm in ARMS:
            row=result["arms"][f"{run}/{arm}"]
            arms[arm]={k:row[k] for k in ("total_s","reasonable_unique","cifs_min")}
            arms[arm]["telemetry"]=samples(run,arm)
        base=arms["cost"]["total_s"]
        summary[run]=dict(arms=arms,relative_gain_pct={arm:100*(arms[arm]["total_s"]/base-1)
                                                      for arm in ("fenced","shared")})
    out=dict(paired_requests=36,parity_all_9_runs=result["parity_ok"],scope="Diagnostic, original gate retained",
             runs=summary)
    (RAW/"q-diagnosis.json").write_text(json.dumps(out,indent=2)+"\n")
    for run, row in summary.items():
        print(run,{arm:round(v["total_s"],2) for arm,v in row["arms"].items()},
              {arm:round(v,2) for arm,v in row["relative_gain_pct"].items()})
    print("exact outputs across all runs",result["parity_ok"])


if __name__=="__main__":
    main()
