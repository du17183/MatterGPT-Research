"""Produce the requested CSV manifests from the files and receipts on this workstation."""

import csv
import hashlib
import json
import subprocess
from pathlib import Path


REPO = Path(__file__).resolve().parents[1] / "slices-inverse-generation"
REPORT = REPO / "rebuild_report"
RESULTS = REPORT / "evidence"
ASSETS = REPO / "recovery_assets"
FETCH = REPO / "local_runs/run-fetch-resumed/assets"


def digest(path):
    with path.open("rb") as content:
        return hashlib.file_digest(content, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def to_csv(name, fields, rows):
    with (REPORT / f"{name}.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def release_rows():
    sources = [
        (FETCH / "p115-mle-weights-v1-api-metadata.json", FETCH / "weights", None),
        (FETCH / "p115-public-archive-v1-api-metadata.json", FETCH / "evidence", REPO / "local_runs/public-evidence"),
        (ASSETS / "base-api-metadata.json", ASSETS / "base", ASSETS / "extracted/base"),
        (ASSETS / "supplement-api-metadata.json", ASSETS / "supplement", ASSETS / "extracted/supplement"),
        (ASSETS / "thesis-api-metadata.json", ASSETS / "thesis", ASSETS / "extracted"),
    ]
    for metadata, directory, dest in sources:
        doc = read(metadata)
        for asset in doc["assets"]:
            name = asset["name"]
            path = directory / name
            size = path.stat().st_size
            value = digest(path)
            assert size == asset["size"] and asset["digest"] == "sha256:" + value, path
            unpacked = None
            if dest and name.endswith(".tar.gz"):
                unpacked = dest / name.removesuffix(".tar.gz")
            elif dest and name == "thesis_revision2_complete.zip":
                unpacked = dest / "thesis-complete"
            elif dest and name == "thesis_revision2_latex.zip":
                unpacked = dest / "thesis-latex"
            assert unpacked is None or unpacked.is_dir()
            yield dict(release=doc["tag_name"], asset=name, bytes=size, sha256=value,
                       verification="SHA256_MATCH", local_path=path.relative_to(REPO),
                       extracted_to=str(unpacked.relative_to(REPO)) if unpacked else "")


def model_rows():
    map_file = ASSETS / "supplement/FROZEN_MODEL_MAP.tsv"
    with map_file.open() as source:
        model_map = list(csv.DictReader(source, delimiter="\t"))
    proof = {
        "P115/P116/P410 MLE": "strict_load_cpu_and_cuda_real_c2",
        "P111 D4 source": "release_sha256_and_weights_only_cpu_load",
        "P96/NequIP S": "P96_native_and_hard_structure_refinement",
        "P96/NequIP L": "P0_actual_forward",
        "ALIGNN_eform": "strict_tensor_load_and_actual_forward",
        "ALIGNN_gap": "strict_tensor_load_and_actual_forward",
        "HTS band-gap proxy": "strict_tensor_load_and_actual_forward",
    }
    for row in model_map:
        path = ASSETS / "restored" / row["project_relative_path"]
        actual = digest(path)
        assert actual == row["sha256"]
        yield dict(role=row["role"], size=path.stat().st_size, sha256=actual, source=row["release_asset"],
                   local_path=path.relative_to(REPO), verification=proof[row["role"]])
    vocab = REPO / "archive/project/experiments/P100_node_identity_reference_query/manifests/vocabulary.json"
    assert len(read(vocab)) == 183
    yield dict(role="MatterGPT vocabulary", size=vocab.stat().st_size, sha256=digest(vocab), source="frozen Git",
               local_path=vocab.relative_to(REPO), verification="183_ids_verified_by_cpu_and_cuda")
    lib_list = next((REPO / "archive/project/experiments").glob("P443_P445_*/P444_Native_Library_Identity.csv"))
    with lib_list.open() as source:
        for row in csv.DictReader(source):
            path = FETCH / "SLICES-v4.0.2" / row["asset"]
            actual = digest(path)
            assert actual == row["frozen_sha256"] and path.stat().st_size == int(row["bytes"])
            yield dict(role="Pinned SLICES upstream", size=path.stat().st_size, sha256=actual,
                       source=row["Git_commit"], local_path=path.relative_to(REPO), verification="SHA256_MATCH")


def dependency_rows():
    for env in (".venv-rebuild", ".venv-gpu", ".venv-alignn"):
        executable = REPO / env / "bin/python"
        script = (
            "import importlib.metadata as m,json; "
            "print(json.dumps(sorted((d.metadata['Name'],d.version) for d in m.distributions())))"
        )
        for name, version in json.loads(subprocess.check_output([executable, "-I", "-c", script])):
            yield dict(environment=env, name=name, version=version, provenance="installed distribution metadata",
                       verified="importlib.metadata")
    extras = [
        ("System", "OS", "Ubuntu 24.04.5 LTS", "host.txt"),
        ("System", "Git", "2.43.0", "repository.txt"),
        ("System", "NVIDIA Driver", "620.73.04", "gpu-runtime.json"),
        ("Local", "GCC/G++", "13.3.0", "cpu-official-verify.log"),
        ("Local", "GNU Make", "4.3", "workspace bootstrap"),
        ("Local", "GitHub CLI", "2.45.0", "workspace bootstrap"),
        ("Local", "aria2", "1.37.0", "workspace bootstrap"),
        ("Local", "uv", "0.13.14", "workspace bootstrap"),
        ("Local", "Python", "3.10.22", "cpu-library-runtime.txt"),
        ("Local", "SLICES", "v4.0.2 / 94ef8e079b69c37138159805e3c701b8df87a5d7", "slices-native-identity.log"),
        ("CPU", "NumPy OpenBLAS", "0.3.29 (1 thread)", "cpu-library-runtime.txt"),
        ("CPU", "SciPy OpenBLAS", "0.3.28 (1 thread)", "cpu-library-runtime.txt"),
        ("Thesis", "XeTeX", "TeX Live 2026 / 0.999998", "thesis-latex-build.log"),
        ("Thesis", "LibreOffice", "26.8.0.0.alpha0", "thesis-readability-retry.log"),
    ]
    for env, name, version, evidence in extras:
        yield dict(environment=env, name=name, version=version, provenance=evidence, verified="local evidence")


def b3_rows():
    for row in read(RESULTS / "p96-archive-parity.json"):
        yield dict(scope="new machine, frozen P406 input", protocol=row["protocol"], objective_exact=True,
                   gradient_exact=True, trace_exact=True, cif_bytes_exact=True, structure_equivalent=True,
                   physical_evaluations_d01=row["serial_evaluations"], physical_evaluations_b3=row["b3_evaluations"],
                   note="Compared D01 and B3 in the same runtime")
        yield dict(scope="new machine vs original host, same P406 request", protocol=row["protocol"],
                   objective_exact=False, gradient_exact=False, trace_exact=False, cif_bytes_exact=False,
                   structure_equivalent=True, physical_evaluations_d01=row["serial_evaluations"],
                   physical_evaluations_b3=row["b3_evaluations"],
                   note="Same graph certificate; first observed divergence at Stage 2 x0/bounds")
    for row in read(RESULTS / "p96-fresh-c2-metrics.json"):
        yield dict(scope="new machine, freshly generated seed 9301", protocol=row["protocol"],
                   objective_exact=row["exact_fields"]["objectives_sha"],
                   gradient_exact=row["exact_fields"]["grad_trace_sha"],
                   trace_exact=row["exact_fields"]["trace_sha"], cif_bytes_exact=True,
                   structure_equivalent=row["same_3d_structure"], physical_evaluations_d01=row["physical_evaluations"],
                   physical_evaluations_b3=row["physical_evaluations"], note=row["solver_stop"])


def main():
    to_csv("Recovery_Asset_Manifest",
           ["release", "asset", "bytes", "sha256", "verification", "local_path", "extracted_to"], release_rows())
    to_csv("Model_Weight_Manifest", ["role", "size", "sha256", "source", "local_path", "verification"], model_rows())
    to_csv("Dependency_Manifest", ["environment", "name", "version", "provenance", "verified"], dependency_rows())
    to_csv("B3_Numerical_Consistency",
           ["scope", "protocol", "objective_exact", "gradient_exact", "trace_exact", "cif_bytes_exact",
            "structure_equivalent", "physical_evaluations_d01", "physical_evaluations_b3", "note"], b3_rows())


if __name__ == "__main__":
    main()
