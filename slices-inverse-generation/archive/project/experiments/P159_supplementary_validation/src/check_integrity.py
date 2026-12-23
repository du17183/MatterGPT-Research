from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import hashlib
import sys

root=Path.cwd()
sibling=root.parent
paths=["P159_periodic_event_transformer_confirmation","P154_P158_high_potential_refinement","P147_P153_next_generation_algorithm_discovery"]

def check(item):
    hd,p=item
    h=hashlib.sha256()
    with p.open("rb") as f:
        for w in iter(lambda:f.read(262144),b""):h.update(w)
    if h.hexdigest()!=hd:raise ValueError(str(p))

label=sys.argv[1] if len(sys.argv)>1 else "parallel_sha_check"
assert label in {"parallel_sha_check","historical_end_sha_check"}
with (root/f"logs/{label}.txt").open("x",buffering=1) as log:
    for folder in paths:
        p=sibling/folder
        reports=[]
        for line in (p/"SHA256SUMS").read_text().splitlines():
            h,n=line.split("  ",1)
            assert len(h)==64 and "final_holdout_sealed" not in n
            reports.append((h,p/n))
        with ThreadPoolExecutor(max_workers=24) as pool:
            for j,_ in enumerate(pool.map(check,reports),1):
                if j%4096==0:print(folder,j,flush=True)
        print(f"{len(reports)} SHA256SUMS",file=log)
