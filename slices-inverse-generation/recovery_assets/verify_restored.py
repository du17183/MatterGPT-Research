"""Verify the byte identities of the unpacked research bundles."""
import csv
import hashlib
from pathlib import Path
import sys

LABELS = (
    "p96-nequip-cpu",
    "p116-generated-results",
    "p406-paired-results",
    "p410-formal-results",
    "alignn-hts-weights-only",
)


def verify(root):
    total = 0
    for label in LABELS:
        count = 0
        with (root / f"_migration_manifest_{label}.csv").open(newline="") as stream:
            for row in csv.DictReader(stream):
                path = root / row["path"]
                if not path.resolve().is_relative_to(root) or path.is_symlink():
                    raise ValueError(f"Invalid restored path: {path}")
                if path.stat().st_size != int(row["size"]):
                    raise ValueError(f"Restored size differs: {path}")
                digest = hashlib.sha256()
                with path.open("rb") as content:
                    for chunk in iter(lambda: content.read(2**20), b""):
                        digest.update(chunk)
                if digest.hexdigest() != row["sha256"]:
                    raise ValueError(f"Restored SHA256 differs: {path}")
                count += 1
        if not count:
            raise ValueError(f"Empty bundle: {label}")
        print(f"{label}: {count} files match SHA256")
        total += count
    print(f"PASS: {total} restored files")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python3 verify_restored.py <extracted-project-root>")
    verify(Path(sys.argv[1]).resolve(strict=True))
