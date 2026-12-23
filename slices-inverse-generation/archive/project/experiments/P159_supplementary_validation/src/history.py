from core159 import *
from pathlib import Path
from collections import defaultdict

v=read(P159/"manifests/P159_Delivery_Validation.json")
assert v["status"]=="PASS" and not v["final_read"]
identities=read(P159/"manifests/frozen_baselines.json")
for k,t in identities.items():assert sha(t["path"])==t["sha256"]
assert sha(P159/"manifests/prereg.md")
c=P153/"N07_hierarchical_periodic_tokenizer"
g=P159/"manifests/gate0_codec.json"
gate=read(g)
assert gate["rows"]==24324 and gate["status"]=="PASS"
files=[c/"bpe_tokenizer.json",c/"bpe_expansions.json",P153/"src/codecs153.py",P153/"src/train_codec153.py",
 next(EXP.glob("P30_*"))/"src/mask30.py", EXP.parent/"p15_20261122/src/constraints.py",
 P[111]/"src/select111.py",P[111]/"src/property111.py",P[111]/"src/reconstruct111.py",
 P[116]/"manifests/experiment_lock.json",
 P159/"P159_Quality_Noninferiority_Report.md",P159/"P159_CPU_Reconstruction_Bottleneck.md",
 P159/"P159E_model_inference_efficiency/P159E_Full_Panel_Replay_Report.md",
 P159/"data/inference_benchmark_cpu/timing.csv",P159/"data/quality_cpu_B3/generated.json",
 P159/"data/quality_cpu_B1/generated.json",P159/"SHA256SUMS",P158/"SHA256SUMS",P153/"SHA256SUMS",
 P153/"data/codec_training/bpe/initial.pt",P153/"data/codec_training/event/initial.pt"]
for p in P[115].glob("manifests/*lock*"):
    if p.is_file():files.append(p)
assert len(files)>=21
out=ROOT/"S0_historical_and_fairness_audit"
if not (out/"Source_Identity.csv").exists():table(out/"Source_Identity.csv",[dict(path=str(p),sha256=sha(p)) for p in files])
for d,n in [(P159,35281),(P158,9723),(P153,7268)]:
    assert len((d/"SHA256SUMS").read_text().splitlines())==n
actual=[int(v.split()[0]) for v in (ROOT/"logs/initial_sha_check.txt").read_text().splitlines()]
assert actual==[35281,9723,7268],actual
save(MAN/"historical_audit.json",dict(frozen_items=sum(actual),baseline_identities=identities,c2_gate=gate,
     final_access=False,n_prior_requests=v["validated_raw_requests"],status="PASS"))
