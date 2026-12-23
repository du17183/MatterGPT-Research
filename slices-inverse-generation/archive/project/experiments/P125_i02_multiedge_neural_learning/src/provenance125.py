"""Receipt for the executed CPU environment and pre-existing inputs."""
from importlib.metadata import version
import json
import os
from pathlib import Path
import socket
import subprocess
import sys

from prep125 import ROOT, P120, P123, P124, I01, AMFR, digest

project = ROOT.parents[1]
slices_repo = project/"repositories/SLICES-v4.0.2"
native = slices_repo/"src/slices"
sources = [P120/"data/roster.csv", P120/"data/aligned_v4.jsonl.gz",
           I01/"data/aligned.jsonl", P123/"data/native_tree_gauges.json",
           P124/"src/common124.py", P124/"src/gauge124.py",
           AMFR/"cohort.jsonl", I01/"src/evaluate122.py",
           native/"core.py", native/"gfnff_helper.py",
           native/"_vendor/gfnff_extra/param_gfnff_legacy86.xtb"]
sources.extend(sorted((native/"_vendor").rglob("*.so")))
with (ROOT/"manifests/input_sources.sha256").open("x") as f:
    for p in sources:
        f.write(digest(p.read_bytes())+"  "+str(p)+"\n")
meta = dict(host=socket.gethostname(), python=sys.version, executable=sys.executable,
            SLICES_commit=subprocess.check_output(["git","-C",str(slices_repo),"rev-parse","HEAD"], text=True).strip(),
            packages={k:version(k) for k in ("torch","numpy","scipy","networkx","pymatgen")},
            gfnff_mode=os.environ.get("SLICES_VENDOR_GFNFF_PARAM_MODE") or "legacy86_overlay (source default)",
            native_override=os.environ.get("SLICES_VENDOR_GFNFF_PARAM_FILE") or None,
            CUDA_VISIBLE_DEVICES=os.environ.get("CUDA_VISIBLE_DEVICES"))
with (ROOT/"manifests/runtime_identity.json").open("x") as f:
    json.dump(meta,f,indent=2)
    f.write("\n")
