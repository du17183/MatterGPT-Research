"""Run the unchanged CPU geometry and property evaluators on bounded graph edits."""
import os
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from time import monotonic
from core166 import DATA, ROOT, read, save, sha, sys

stage = "repair_evaluation"
folder = DATA / stage / "evaluation"
work = folder / "work"

def recover_geometry():
    from geometry110 import key
    from guarded_cpu96 import GeometryDeadline
    from pymatgen.core import Structure
    from replay95 import copies

    start = monotonic()
    records = read(work / "generated.json")
    pairs = {key(row): row for row in records}
    output = work / "p96_recovery"
    output.mkdir()
    copies()
    geometry = {}
    for ident in pairs:
        prior = work / "p96" / "work" / ident / "delivery.json"
        if prior.is_file():
            delivery = read(prior)
            assert delivery["key"] == ident
            if delivery["valid"]:
                assert sha(delivery["cif"]) == delivery["cif_sha256"]
                assert sha(delivery["structure_json"]) == delivery["structure_sha256"]
            geometry[ident] = delivery
    recovered = len(geometry)
    pending = sorted(set(pairs) - set(geometry))
    workers = 3

    def lane(index):
        results = {}
        for ident in pending[index::workers]:
            row = pairs[ident]
            path = output / "work" / ident
            path.mkdir(parents=True)
            # Dedicated guard also guarantees cleanup after startup faults.
            try:
                with GeometryDeadline(output / f"lane_{index}") as guard:
                    receipt = guard.call(row["slices"], row["reconstruction_seed"], 0, path)
                import hashlib
                assert receipt["input_sha256"] == hashlib.sha256(row["slices"].encode()).hexdigest()
                cif = receipt.get("cif")
                parsed = False
                structure = None
                if cif:
                    from pathlib import Path
                    assert sha(cif) == receipt["cif_sha256"]
                    parsed = len(Structure.from_file(cif)) > 0
                    structure = str(Path(cif).with_suffix(".json"))
                delivered = dict(key=ident, status=receipt["status"], parsed=parsed, cif=cif,
                    reason=receipt.get("reason"), valid=parsed and receipt["status"] == "UNIQUE_CIF",
                    source_path=str(path/"guarded_result.json") if (path/"guarded_result.json").is_file() else str(path/"deadline.json"),
                    cif_sha256=receipt.get("cif_sha256"), structure_json=structure,
                    structure_sha256=sha(structure) if parsed else None)
            except RuntimeError as exc:
                delivered = dict(key=ident, status="CPU_BACKEND_ERROR", reason=repr(exc),
                                 valid=False, parsed=False, cif=None, structure_sha256=None)
            save(path / "delivery.json", delivered)
            results[ident] = delivered
            print(ident, delivered["status"], flush=True)
        return results

    with ThreadPoolExecutor(max_workers=workers) as executor:
        for results in executor.map(lane, range(workers)):
            geometry.update(results)
    assert len(geometry) == len(pairs)
    rows = [row | dict(geometry=geometry[key(row)]) for row in records]
    save(work / "endpoint_records.json", rows)
    save(work / "geometry_receipt.json", dict(input=len(rows), unique_jobs=len(pairs),
         validated_prior_receipts=recovered, additional_jobs=len(pending), workers=workers,
         seconds=monotonic()-start, status_counts=dict(Counter(r["geometry"]["status"] for r in rows))))


def evaluate(mode):
    if os.environ.get("CUDA_VISIBLE_DEVICES") != "":
        raise RuntimeError("CPU-only pilot")
    if mode == "geometry":
        import geometry110
        candidates = read(DATA / "n18_evaluation_requests.json")
        work.mkdir(parents=True)
        if not candidates:
            save(work / "no_inputs.json", {"requests": 0, "status": "NOT_RUN"})
            return
        records = [
            row | dict(record_id=row["id"], row_id=row["id"], target_id=row["target"],
                       terminal="NATURAL_EOS", readout_status="OK", reconstruction_seed=row["n"])
            for row in candidates
        ]
        save(work / "generated.json", records)
        save(work / "generation_receipt.json", {"records": len(records), "source": "bounded graph edits"})
        geometry110.D = folder
        geometry110.main("work")
    elif mode == "recover_geometry":
        recover_geometry()
    elif mode in ("p0", "alignn"):
        import property111
        rows = read(work / "endpoint_records.json")
        if not any(row["geometry"]["valid"] for row in rows):
            save(work / f"{mode}_no_eligible_inputs.json", {"requests": 0, "status": "NOT_RUN"})
            return
        property111.D = DATA
        property111.main(stage, mode)
    else:
        raise ValueError(mode)


if __name__ == "__main__":
    evaluate(sys.argv[1])
