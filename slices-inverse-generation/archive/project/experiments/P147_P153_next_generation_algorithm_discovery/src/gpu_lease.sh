#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
idx=$1
job=$2
host="$(hostname -s)"
[[ "$host" =~ ^h20-[123]$ ]]
export P153_LEASE_HOST="$host"
case "$job" in codec_fit) script=src/train_codec153.py ;; codec_infer) script=src/sample_codec153.py ;; edit_fit) script=src/edit153.py ;; *) exit 2 ;; esac
test ! -e STOP_GPU
sha256sum -c manifests/prereg.sha256
python3 - "$idx" "$job" <<'PY'
from datetime import datetime,timezone
from glob import glob
from time import sleep,time
from pathlib import Path
import json, os, sys, subprocess
idx,task=sys.argv[1:]
def query(cmd):
    return subprocess.check_output(['nvidia-smi','-i',idx,*cmd,'--format=csv,noheader,nounits'],timeout=8,text=True)
evidence=[]
for _ in range(3):
    status=query(['--query-gpu=index,uuid,name,memory.used,memory.total,utilization.gpu']).strip().split(', ')
    procs=query(['--query-compute-apps=gpu_uuid,pid,used_memory']).strip()
    evidence.append(dict(utc=datetime.now(timezone.utc).isoformat(),status=status,processes=procs))
    sleep(1)
Path(f'logs/{task}_gpu_precheck.json').open('x').write(json.dumps(evidence,indent=2)+'\n')
assert all(len(r['status'])==6 and r['status'][0]==idx and r['status'][2]=='NVIDIA H20' and int(r['status'][3])<=64 and int(r['status'][5])==0 and not r['processes'] for r in evidence),evidence
used=sum(json.loads(Path(p).read_text())['gpu_h'] for p in glob('manifests/*_lease_receipt.json'))
assert 0<=used<32
assert not (set(glob('manifests/*_lease.json'))-{p.replace('_receipt.json','.json') for p in glob('manifests/*_lease_receipt.json')})
limits={'codec_fit':6,'codec_infer':2,'edit_fit':5}
data=dict(host=os.environ['P153_LEASE_HOST'],uuid=evidence[-1]['status'][1],index=int(idx),idle_resident_pids=[],initial_gpu_h=used,
          wall_s=int(min(32-used,limits[task])*3600)-120,start_epoch=time(),declaration='P153 '+task,
          authorization='manifests/user_protocol.md sections XII and XX')
Path(f'manifests/{task}_lease.json').open('x').write(json.dumps(data,indent=2)+'\n')
PY
export P153_GPU_LEASE_UUID=$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["uuid"])' "manifests/${job}_lease.json")
export P153_SCOPE_TIMEOUT_S=$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["wall_s"])' "manifests/${job}_lease.json")
rc=0
extra=()
bash src/runtime.sh "gpu_$job" "$script" "manifests/${job}_lease.json" "${extra[@]}" || rc=$?
python3 - "$idx" "$job" "$rc" <<'PY'
from pathlib import Path
import json,sys,subprocess,time
idx,job,rc=sys.argv[1:]
lk=json.loads(Path(f'manifests/{job}_lease.json').read_text())
z=subprocess.run(['nvidia-smi','-i',idx,'--query-compute-apps=gpu_uuid,pid,used_memory','--format=csv,noheader,nounits'],timeout=10,capture_output=True,text=True)
wall=time.time()-lk['start_epoch']
r=dict(exit=int(rc),gpu_h=wall/3600,wall_s=wall,uuid=lk['uuid'],host=lk['host'],index=idx,after=z.stdout,after_error=z.stderr)
Path(f'manifests/{job}_lease_receipt.json').open('x').write(json.dumps(r,indent=2)+'\n')
PY
exit "$rc"
