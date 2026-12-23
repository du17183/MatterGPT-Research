"""Audit consumed historical assets against published manifests when available."""
import hashlib
from pathlib import Path
from conditional import R,D
from data189 import dump,sha

E=R.parent
assets={
 "P180_P184_gauge_feasible_discrete_diffusion":("src/model184.py","src/sample184.py","data/graphs.npz",
             "data/domain.json","data/split_manifest.csv","P183_gpu_training/B1_18001_gpu_step2000.pt"),
 "P185_P189_periodic_multiedge_diffusion":("data/channels.npz","data/domain.json","src/pmd189.py",
             "src/sample189.py","data/training/C1_18501/step24000.pt","data/training/C2_random_18501/step24000.pt",
             "data/training/M0_18501/step24000.pt"),
 "P141_P145_transformer_property_learning":("data/dataset_A_snapshot.jsonl.gz",),
 "P111_diversity_preserving_generation":("src/property111.py","src/metrics111.py","src/select111.py"),
 "P96_component_aware_reconstruction_backend":("src/guarded_cpu96.py","src/reconstruction_backend.py"),
 "P30_constrained_curriculum":("src/mask30.py",)
}
records={}
for original,paths in assets.items():
    root=E/original
    if not root.is_dir():
        n=original.split("_")[0]
        root=next(E.glob(f"{n}_*"))
    hashfile=root/"SHA256SUMS"
    pinned={p.lstrip("*").removeprefix("./"):h for h,p in (line.split(maxsplit=1)
            for line in hashfile.read_text().splitlines() if line.strip())} if hashfile.is_file() else {}
    for p in paths:
        f=root/p
        if not f.exists():
            records[str(f)]=dict(status="NOT_LOCATED")
            continue
        digest=sha(f)
        registered=pinned.get(p) or pinned.get(str(f))
        if registered:
            assert registered==digest,(p,digest,registered)
        records[str(f)]=dict(actual=digest,registered=registered,status="MATCH" if registered else "HASH_RECORDED_NO_LOCAL_MANIFEST_ENTRY")
dump(D/"historical_assets.json",records)
