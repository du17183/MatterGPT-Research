"""Map verified archives into one local root and record every duplicate path."""

import argparse
import csv
import hashlib
import os
import shutil
from pathlib import Path


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def same_item(left, right):
    if left.is_symlink() and right.is_symlink():
        return os.readlink(left) == os.readlink(right)
    if left.is_symlink() or right.is_symlink():
        return False
    return left.stat().st_size == right.stat().st_size and sha(left) == sha(right)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument("duplicates", type=Path)
    parser.add_argument("bundles", nargs="+", type=Path)
    args = parser.parse_args()
    args.destination.mkdir(mode=0o700)
    provenance = {}
    preserved = 0
    conflicts = 0
    with args.duplicates.open("x", newline="", encoding="utf-8") as stream:
        log = csv.writer(stream)
        log.writerow(["project_relative_path", "first_archive_directory", "second_archive_directory", "result"])
        for bundle in args.bundles:
            bundle = bundle.resolve(strict=True)
            for src in sorted(bundle.rglob("*")):
                if src.is_dir() and not src.is_symlink():
                    continue
                path = src.relative_to(bundle)
                if path in provenance:
                    previous = provenance[path]
                    identical = same_item(src, previous)
                    conflicts += not identical
                    log.writerow([path, previous, src, "identical" if identical else "conflict_both_preserved"])
                    continue
                dest = args.destination / path
                if not dest.parent.resolve().is_relative_to(args.destination.resolve()):
                    raise ValueError(f"assembled path would follow an external link: {dest}")
                dest.parent.mkdir(parents=True, exist_ok=True)
                if src.is_symlink():
                    dest.symlink_to(os.readlink(src))
                else:
                    shutil.copy2(src, dest, follow_symlinks=False)
                preserved += 1
                provenance[path] = src
    print(f"{preserved:,} paths assembled, {conflicts:,} different duplicate paths retained in separate archives")


if __name__ == "__main__":
    main()
