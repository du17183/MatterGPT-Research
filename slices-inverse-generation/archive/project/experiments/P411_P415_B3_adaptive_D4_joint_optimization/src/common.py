"""Paths, deterministic identities and portable tabular output."""
from pathlib import Path
import csv
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT.parent
PROJECT = EX.parent
P410 = EX / "P407_P410_final_system_integration_and_thesis_freeze"
P116 = EX / "P116_independent_target_generalization"
ARCHIVE = P116 / "data/test"
FROZEN_D4 = EX / "P111_diversity_preserving_generation/src/select111.py"
DIR = {
    411: ROOT/"P411_reconstruction_redundancy_oracle",
    412: ROOT/"P412_incremental_D4_early_stopping",
    413: ROOT/"P413_cost_aware_dual_budget_selection",
    414: ROOT/"P414_independent_online_confirmation",
    415: ROOT/"P415_final_contribution_decision",
}
M = ROOT/"manifests"
R = ROOT/"raw"
SEED = 411415

def key(value):
    return hashlib.sha256(value.encode()).hexdigest()

def sha(path):
    with Path(path).open("rb") as source:
        digest = hashlib.sha256()
        for block in iter(lambda:source.read(1048576), b""):
            digest.update(block)
        return digest.hexdigest()

def read(path):
    return json.loads(path.read_text())

def save(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, allow_nan=False, indent=2)+"\n")

def rows(path):
    with path.open(newline="") as source:
        return list(csv.DictReader(source))

def table(path, records):
    records = list(records)
    if not records:
        raise ValueError(f"No rows for {path}")
    fields = list(dict.fromkeys(k for row in records for k in row))
    with path.open("w", newline="") as destination:
        writer = csv.DictWriter(destination, fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows({k:json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict, tuple)) else v
                          for k,v in row.items()} for row in records)

def md(folder, name, text):
    (folder/name).write_text(text.strip()+"\n")

def hashes(manifest):
    return {p.removeprefix("./"):h for line in manifest.read_text().splitlines() if line for h,p in (line.split("  ", 1),)}

def verify(path, expected):
    actual=sha(path)
    if actual!=expected:
        raise ValueError(f"Identity mismatch for {path}: {actual}")
    return actual
