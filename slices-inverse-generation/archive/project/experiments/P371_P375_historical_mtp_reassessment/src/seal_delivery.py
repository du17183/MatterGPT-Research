"""Write SHA256SUMS and one checksum view per stage."""
import hashlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
VIEWS = {f"manifests/P{stage}_SHA256SUMS" for stage in range(371, 376)}


def hash_file(relative):
    out = hashlib.sha256()
    with (ROOT / relative).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            out.update(block)
    return f"{out.hexdigest()}  {relative}\n"


def main():
    names = sorted(str(path.relative_to(ROOT)) for path in ROOT.rglob("*")
                   if path.is_file() and not path.is_symlink())
    names = [p for p in names if p != "SHA256SUMS" and p not in VIEWS]
    with ThreadPoolExecutor(max_workers=6) as pool:
        entries = dict(zip(names, pool.map(hash_file, names)))
    for view in sorted(VIEWS):
        stage = re.search(r"P37[1-5]", view).group()
        evidence_prefixes = {
            "P371": ("evidence/inventory", "evidence/final_inventory", "evidence/all_directories", "evidence/coverage"),
            "P372": ("manifests/lineage",),
            "P373": ("evidence/p45_", "evidence/p86_", "evidence/p89_", "evidence/two_step", "evidence/selected_weight"),
            "P374": ("manifests/ideas", "manifests/idea_boundaries"),
            "P375": ("evidence/top5_", "manifests/top5_cpu"),
        }
        values = [line for name,line in entries.items()
                  if name.startswith((stage + "_", *evidence_prefixes[stage]))]
        (ROOT / view).write_text("".join(values))
        entries[view] = hash_file(view)
    (ROOT / "SHA256SUMS").write_text("".join(entries[p] for p in sorted(entries)))
    print(f"Sealed {len(entries)} paths")


if __name__ == "__main__":
    main()
