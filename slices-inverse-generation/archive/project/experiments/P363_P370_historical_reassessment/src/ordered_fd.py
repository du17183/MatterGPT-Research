"""Run new paired P96 trials using the archived isolated request worker."""
import concurrent.futures
import csv
import hashlib
import json
import os
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
EX = HERE.parent
OLD = next(EX.glob("P348_P352*"))
RESERVE = OLD / "manifests/reserved64.json"
FD_DIR = HERE / "raw/ordered_fd"

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def identity_audit():
    reserved = json.loads(RESERVE.read_text())
    archived = next(EX.glob("P343_P347*")) / "manifests/independent_roster_from_P342.json"
    expected = next(line.split()[0] for line in (OLD/"SHA256SUMS").read_text().splitlines()
                    if line.endswith("manifests/reserved64.json"))
    if digest(RESERVE) != expected or digest(archived) != expected or len(reserved) != 64:
        raise RuntimeError("Frozen roster hash or cardinality mismatch")
    operative = [
        ("P314_P337*", "P337_final_report/P337_Independent_Confirmation.csv"),
        ("P338_P342*", "P342_independent_confirmation/P342_Independent_Results.csv"),
        ("P343_P347*", "manifests/p346_endpoint_roster.json"),
        ("P343_P347*", "P347_final_confirmation/P347_Independent_Confirmation.csv"),
        ("P348_P352*", "manifests/p351_run_lock.json"),
        ("P353_P357*", "manifests/development60.json"),
        ("P353_P357*", "manifests/p356_q06_full_roster.json"),
        ("P353_P357*", "manifests/p356_strong_roster.json"),
        ("P353_P357*", "P357_independent_confirmation/P357_Independent_Confirmation.csv"),
        ("P358_P362*", "manifests/reconstruction60.json"),
        ("P358_P362*", "manifests/p361_reference_roster.json"),
        ("P358_P362*", "P362_independent_confirmation/P362_Independent_Confirmation.csv"),
    ]
    checked = []
    for pattern, relative in operative:
        path = next(EX.glob(pattern)) / relative
        text = path.read_text()
        hits = {k: sorted(str(row[k]) for row in reserved if row.get(k) and str(row[k]) in text)
                for k in ("request", "graph_sha", "input_sha")}
        checked.append(dict(path=str(path.relative_to(EX)), sha256=digest(path), matches=hits))
    report = dict(roster_sha256=expected, count=len(reserved), scanned=checked,
                  overlap=any(any(x["matches"].values()) for x in checked),
                  scope="accessible execution manifests and confirmation summaries. P146 excluded.")
    (HERE / "raw/fd_identity_audit.json").write_text(json.dumps(report, indent=2))
    return report

def main():
    mode = sys.argv[1]
    report = identity_audit()
    if mode == "audit":
        return
    FD_DIR.mkdir(exist_ok=True)
    job_roster = json.loads((OLD/"manifests/p351_run_lock.json").read_text())["roster"]
    arms = ("B0", "B1", "B6", "B8", "B2")
    if mode in ("independent","tiling_confirm"):
        if report["overlap"]:
            raise RuntimeError("Reserved roster overlaps a prior execution manifest")
        job_roster = json.loads(RESERVE.read_text())
        if mode == "tiling_confirm":
            arms = ("B6","B11")
    elif mode in ("endpoints","repair_endpoints"):
        arms = ("B0",)
        job_roster = []
        online = json.loads((HERE / "raw/online_search.json").read_text())
        strings = ({raw for row in online["receipts"] for raw in row["native"]}
                   if mode=="endpoints" else set())
        repair_file = HERE / "raw/online_repair.json"
        if repair_file.is_file():
            strings.update(r["raw"] for r in json.loads(repair_file.read_text()) if r.get("raw"))
        for raw in sorted(strings):
            identity = hashlib.sha256(raw.encode()).hexdigest()
            job_roster.append(dict(raw=raw, seed=int(identity[:8],16), index=0, case_id=identity))
    else:
        job_roster = [r for name in ("fast", "slow", "failure") for r in
                      [q for q in job_roster if q["stratum"] == name][:2]]
    local_worker = HERE / "src/p96_worker.py"
    namespace = runpy.run_path(str(local_worker))
    lane = namespace["Lane"]
    target = FD_DIR / mode
    namespace["worker"].__globals__["D"] = target
    (target / "workers").mkdir(parents=True, exist_ok=True)
    n = min({"independent":12, "tiling_confirm":12, "endpoints":2, "repair_endpoints":2}.get(mode,6), len(job_roster))
    def work(i):
        with lane(target / "workers" / str(i)) as worker:
            for job in job_roster[i::n]:
                worker.block(job, arms, "ordered_c")
    with concurrent.futures.ThreadPoolExecutor(max_workers=n) as pool:
        list(pool.map(work, range(n)))

if __name__ == "__main__":
    main()
