"""Verify run invariants and seal immutable output data."""
import csv
import hashlib
import json
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STAGES = (
    "P348_stage2_objective_audit",
    "P349_jacobian_sparsity_analysis",
    "P350_derivative_implementations",
    "P351_lbfgsb_integration",
    "P352_independent_confirmation",
)


def digest(path):
    result = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def rows(path):
    with path.open(newline="") as handle:
        return list(csv.DictReader(handle))


def run_check(*paths):
    subprocess.run(("sha256sum", "-c", "--strict", "--quiet", *paths), cwd=ROOT, check=True)


def check_counts():
    a, b, c, d, e = [ROOT / stage for stage in STAGES]
    assert len(rows(a / "P348_Residual_Definition.csv")) == 3547
    patterns = rows(b / "P349_Jacobian_Pattern.csv")
    assert len(patterns) == 18 and all(
        row["complete"] == "True" and row["axis_cost"] == row["color_cost"] == row["lower_bound_chi"]
        for row in patterns
    )
    assert sum(int(row["axis_cost"]) for row in patterns) == 656
    sparse = rows(b / "P349_Sparsity_Correctness.csv")
    assert len(sparse) == 72 and all(row["numeric_match"] == "True" for row in sparse)

    gradients = rows(c / "P350_Gradient_Accuracy.csv")
    assert len(gradients) == 432 and all(row["pass_grad"] == "True" for row in gradients)
    batches = [row for row in gradients if row["arm"] == "compiled_order_batch"]
    assert len(batches) == 36 and all(
        row["gradient_bitwise_native"] == "True" and row["all_stencil_bitwise"] == "True" for row in batches
    )

    receipt_paths = sorted((d / "replays").glob("*/*/receipt.json"))
    receipt_status = defaultdict(dict)
    for path in receipt_paths:
        receipt = json.loads(path.read_text())
        if receipt.get("cif"):
            assert digest(Path(receipt["cif"])) == receipt["cif_sha"]
        receipt_status[path.parents[1].name][path.parent.name] = receipt["status"]
    assert len(receipt_paths) == 96 and len(receipt_status) == 12
    arms = {"B0", "B1", "B2", "B4", "B5", "B6", "B7", "B9"}
    assert all(x.keys() == arms and x["B0"] == x["B1"] == x["B6"] for x in receipt_status.values())
    assert Counter(x["B0"] for x in receipt_status.values())["UNIQUE_CIF"] == 9
    geom = [row for row in rows(d / "P351_Geometry_Comparison.csv") if row["arm"] == "B6"]
    checks = ("same_status", "from_same_x0", "from_same_target", "from_same_bound", "same_x_end",
              "same_cif_sha", "same_logical_F", "same_gradient_requests", "same_accepted_iterations",
              "same_geometry_diagnostics", "same_nequip_last")
    assert len(geom) == 12 and all(row[key] == "True" for row in geom for key in checks)
    calls = rows(e / "P352_Objective_Evaluation_Count.csv")
    assert len(calls) == 96 and all(row["within_actual_f_budget"] != "False" for row in calls)
    for arm in ("B0", "B1", "B6"):
        assert sum(int(row["F_logical"] or 0) for row in calls if row["arm"] == arm) == 33480

    assert len(list(e.glob("P352_*"))) == 25
    independent, = rows(e / "P352_Independent_Confirmation.csv")
    assert independent["executed"] == "0" and independent["status"] == "NOT_RUN_P351_NOVELTY_GATE"
    assert len(rows(e / "P352_Next_20_Directions_Registry.csv")) == 20
    artifact_names = (e / "P352_README.md").read_text()
    assert "第二创新点未放行" in artifact_names
    print("PASS: 18 dependence problems, 656 variable instances, 3,547 residual rows, 72 support checks.")
    print("PASS: 432 gradient rows, including 36/36 bitwise ordered-batch checks.")
    print("PASS: 96 receipts, 12 paired requests, 9 recovered CIFs per exact arm, per-CIF SHA rechecked.")
    print("PASS: B0/D01/B6 materialized F = 33,480 each; trajectory endpoints and diagnostics match.")
    print("PASS: 25 named final files before SHA, independent confirmation not run, 20 designs registered.")


def write_sums(base, guarded):
    manifest = base / "SHA256SUMS"
    paths = sorted(path for path in base.rglob("*") if path.is_file() and guarded(path) and path != manifest)
    manifest.write_text("".join(f"{digest(path)}  {path.relative_to(base)}\n" for path in paths))
    subprocess.run(("sha256sum", "-c", "--strict", "--quiet", manifest.name), cwd=base, check=True)
    print(f"PASS: {base.name} verified {len(paths)} SHA256 entries.")


def seal():
    for stage in STAGES:
        write_sums(ROOT / stage, lambda path: "__pycache__" not in path.parts)

    def durable(path):
        rel = path.relative_to(ROOT)
        if "__pycache__" in rel.parts:
            return False
        if rel.parts[0] == "runtime":
            return path.suffix == ".pth"
        return True

    write_sums(ROOT, durable)


if __name__ == "__main__":
    import sys
    if "--seal" in sys.argv:
        seal()
    else:
        run_check(*(str(Path("manifests") / name) for name in (
            "prereg.sha256", "source.sha256", "p348_gate.sha256", "p349_gate.sha256",
            "p350_first_source_verified.sha256", "p350_corrected_source.sha256",
            "p350_actual.sha256", "p351_gate.sha256")))
        check_counts()
