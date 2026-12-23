"""Check historical manifests for core artifacts without opening unrelated payloads."""
from pathlib import Path
import csv
import hashlib

OUT = Path(__file__).resolve().parents[1]
EX = OUT.parent


def digest(path):
    sha = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            sha.update(block)
    return sha.hexdigest()


def recognized(name):
    lower = name.lower()
    return lower in {"readme.md", "config/contract.md", "config/pilot.json"} or (
        lower.startswith(("src/", "configs/", "manifests/", "reports/"))
        and lower.endswith((".py", ".md", ".json", ".csv", ".sh", ".tsv", ".yaml"))
    ) or lower.endswith(("/updates.jsonl", "/outcomes.json")) or (
        "/analysis/rows_" in lower and lower.endswith(".json")
    )


def main():
    output = []
    for stage in (45, 86, 88, 89):
        base = next(EX.glob(f"P{stage}_*"))
        manifest = base / "SHA256SUMS"
        for line in manifest.read_text().splitlines():
            fields = line.split(maxsplit=1)
            if len(fields) != 2:
                continue
            expected, name = fields
            name = name.removeprefix("./")
            if not recognized(name):
                continue
            path = base / name
            try:
                actual = digest(path)
                status = "MATCH" if actual == expected else "MISMATCH"
            except OSError as error:
                actual, status = "", f"UNAVAILABLE: {error}"
            output.append(dict(stage=stage, path=str(path), expected_sha256=expected, actual_sha256=actual, status=status))
    with (OUT / "evidence/core_sha_verification.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, output[0].keys())
        writer.writeheader()
        writer.writerows(output)
    for stage in (45, 86, 88, 89):
        rows = [x for x in output if x["stage"] == stage]
        print(stage, len(rows), sum(x["status"] == "MATCH" for x in rows), flush=True)


if __name__ == "__main__":
    main()
