"""Enumerate all remaining paths while prioritizing informational files over generated scratch."""
import os
import re
from concurrent.futures import ThreadPoolExecutor, as_completed

from scan_assets import R, root_specs, scan

OUT = R / "evidence" / "inventory_bounded"
FULL = R / "evidence" / "inventory"


def main():
    OUT.mkdir(exist_ok=True)
    ready = {p.name[:-9] for p in FULL.glob("*.dirs.csv")}
    roots = list(root_specs())
    remaining = [s for s in roots if s[0].name not in ready or s[0].name == "logs"]
    with ThreadPoolExecutor(max_workers=8) as executor:
        work = {executor.submit(scan, item, OUT, True): item for item in reversed(remaining)}
        for future in as_completed(work):
            root, scope, dirs, classes, kinds = future.result()
            print(root, dirs, sum(classes.values()), flush=True)


if __name__ == "__main__":
    main()
