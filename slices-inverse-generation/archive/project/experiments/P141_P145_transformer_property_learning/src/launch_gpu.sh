#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
uuid=GPU-REDACTED
index=0
export P141_GPU_LEASE_UUID="$uuid" P141_SCOPE_TIMEOUT_S=14400
test "$(hostname -s)" = compute-2
test -f manifests/engineering_gate.json
test ! -f manifests/gpu_lease.json
{
  hostname
  date -u '+%FT%TZ'
  nvidia-smi -i "$uuid" --query-gpu=index,uuid,name,memory.used,memory.total,utilization.gpu --format=csv,noheader,nounits
  nvidia-smi -i "$uuid" --query-compute-apps=gpu_uuid,pid,used_memory --format=csv,noheader,nounits
  nvidia-smi pmon -i "$index" -s u -c 3
} > logs/gpu_prelaunch.txt
python3 - "$uuid" "$index" <<'PY'
import json,sys,time
from pathlib import Path
p=Path("logs/gpu_prelaunch.txt").read_text().splitlines()
u,index=sys.argv[1],int(sys.argv[2])
g=p[2].split(", ")
assert g[:3]==["0",u,"NVIDIA H20"] and int(g[3])<2048 and int(g[5])<=2,g
allowed={2045021,2514654}
for ln in p[3:]:
    if ln.startswith(u):
        fr=ln.split(", ")
        assert int(fr[1]) in allowed and int(fr[2])<=512,fr
    elif ln.lstrip()[:1].isdigit():
        fields=ln.split()
        if fields[1].isdigit():
            assert int(fields[1]) in allowed and fields[3] in {"-","0"} and fields[4] in {"-","0"},ln
with Path("manifests/gpu_lease.json").open("x") as f:
    json.dump(dict(host="compute-2",uuid=u,index=index,idle_resident_pids=sorted(allowed),wall_s=14400,
                   start_epoch=time.time(),declaration="P141–P144 single-device pilot; GPU0 inactive resident PIDs only",
                   authorization="manifests/user_protocol.md sections 7–8",initial_gpu_h=0),f,indent=2)
PY
state=0
bash src/runtime.sh gpu_campaign src/train141.py manifests/gpu_lease.json || state=$?
export P141_RUN_STATUS="$state"
{
  date -u '+%FT%TZ'
  nvidia-smi -i "$uuid" --query-compute-apps=gpu_uuid,pid,used_memory --format=csv,noheader,nounits
} > logs/gpu_release.txt
python3 - <<'PY'
import json,os,time
from pathlib import Path
lk=json.loads(Path("manifests/gpu_lease.json").read_text())
log=Path("logs/gpu_release.txt")
pids=[int(ln.split(", ")[1]) for ln in log.read_text().splitlines() if ln.startswith(lk["uuid"])]
status=int(os.environ["P141_RUN_STATUS"])
dt=time.time()-lk["start_epoch"]
with Path("manifests/gpu_lease_receipt.json").open("x") as f:
    json.dump(dict(status=status,gpu_h=dt/3600,wall_s=dt,resident_pids_after=pids,no_own_context=set(pids)<=set(lk["idle_resident_pids"])),f,indent=2)
PY
exit "$state"
