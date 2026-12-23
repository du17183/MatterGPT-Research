"""Run the sealed arm order serially and refuse to replace completed receipts."""
import json
from pathlib import Path
import subprocess
import sys

wave=Path(__file__).resolve().parents[1]
config=json.loads((wave/"config"/sys.argv[1]).read_bytes())
phase=sys.argv[2]
runner=(wave/"src"/"arm.sh").read_text()
selected=set(sys.argv[3:] or config["cohorts"])
for name,case in config["cohorts"].items():
    if name not in selected:
        continue
    for arm in case["order"]:
        out=wave/"raw"/f"{phase}-{name}-{arm}"
        if (out/"runtime.json").is_file() and (out/"startup_schedule.json").is_file():
            continue
        if out.exists():
            raise RuntimeError(f"Unfinished arm requires inspection before retry: {out}")
        command=["bash","-c",runner,str(wave/"src"/"arm.sh"),phase,name,
                 str(case["weights"]),str(case["seed"]),str(config["targets_per_block"]),arm]
        subprocess.run(command,check=True)
