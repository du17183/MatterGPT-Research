#!/usr/bin/env bash
set -euo pipefail

usage() {
  echo "Usage: bash scripts/rebuild_new_server.sh <verify|fetch|cli-smoke|p96-smoke> <new-directory>" >&2
  exit 2
}
[[ $# == 2 ]] || usage
case "$1" in verify|fetch|cli-smoke|p96-smoke) ;; *) usage ;; esac

repo=$(CDPATH= cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
mkdir -- "$2"
out=$(CDPATH= cd -- "$2" && pwd)
audit="$repo/archive/project/experiments/P443_P445_final_repository_audit"
python_bin=${PYTHON_BIN:-python}
export CUDA_VISIBLE_DEVICES='' NVIDIA_VISIBLE_DEVICES='' PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
export MPLCONFIGDIR="$out/mpl" XDG_CACHE_HOME="$out/cache" HF_HOME="$out/hf" DGLDEFAULTDIR="$out/dgl"
unset PYTHONPATH

case "$1" in
  verify)
    (cd "$repo" && sha256sum -c --quiet manifests/P445_Public_Changes.sha256)
    "$python_bin" -B "$audit/scripts/verify_rebuild.py" "$repo" "$out/replay"
    "$python_bin" -B - "$out/replay" "$repo" <<'PY'
import csv
import json
import sys
from pathlib import Path

replay, repo = map(Path, sys.argv[1:])
report = json.loads((replay / "results.json").read_text())
expected = {"c2_d4_unit", "p115", "b3_budget", "p410_figures"}
assert report["operations"].keys() == expected, report["operations"]
assert all(check["returncode"] == 0 for check in report["operations"].values()), report["operations"]
assert report.get("ordered_fp64", {}).get("finite_difference_bitwise") is True, report.get("ordered_fp64")
assert len(report["p410_tables"]) == 15
assert all(row["tex_sha256"] == row["regenerated_tex_sha256"] for row in report["p410_tables"])
figures = report["p410_figure_source_csv"]
assert figures["archive_files"] == figures["outputs_written"] == 12, figures
frozen = repo / "archive/project/experiments/P407_P410_final_system_integration_and_thesis_freeze/figures"
for source in sorted(frozen.glob("Fig*.csv")):
    with source.open(newline="") as original, (replay / "P410/figures" / source.name).open(newline="") as restored:
        assert list(csv.reader(original)) == list(csv.reader(restored)), source.name
print("PASS: CPU tests, P115 replay, B3 arithmetic and budget, P410 figure data and tables")
PY
    ;;
  fetch)
    bash "$audit/scripts/restore_frozen_assets.sh" "$out/assets"
    ;;
  cli-smoke)
    : "${SLICES_UPSTREAM:?set SLICES_UPSTREAM to the restored SLICES checkout}"
    : "${MATTERGPT_WEIGHTS:?set MATTERGPT_WEIGHTS to the restored weights directory}"
    "$python_bin" -B "$audit/scripts/frozen_generation.py" "$repo" "$SLICES_UPSTREAM" \
      "$MATTERGPT_WEIGHTS" "$out/generation.json"
    "$python_bin" -B - "$out/generation.json" <<'PY'
import json
import sys
from pathlib import Path

rows = json.loads(Path(sys.argv[1]).read_text())
assert {row["seed"] for row in rows} == {9301, 9302, 9303} and len(rows) == 3
assert all(row["strict_checkpoint_load"] and row["status"] == "EOS" and row["native_parse"] for row in rows)
print("PASS: three frozen checkpoints generated native-parseable SLICES")
PY
    ;;
  p96-smoke)
    : "${SLICES_UPSTREAM:?set SLICES_UPSTREAM to the restored SLICES checkout}"
    : "${GENERATION_JSON:?set GENERATION_JSON to the cli-smoke result}"
    : "${SLICES_NEQUIP_MODEL_S:?set SLICES_NEQUIP_MODEL_S to the frozen S potential}"
    : "${SLICES_NEQUIP_MODEL_L:?set SLICES_NEQUIP_MODEL_L to the frozen L potential}"
    upstream=$(CDPATH= cd -- "$SLICES_UPSTREAM" && pwd)
    test "$(git -C "$upstream" rev-parse HEAD)" = 94ef8e079b69c37138159805e3c701b8df87a5d7
    relative_ref=MatterGPT/2_decode/workflow/chemPotMP.json
    reference="$upstream/$relative_ref"
    archived_ref="$repo/archive/project/repositories/SLICES-v4.0.2/$relative_ref"
    reference_sha=a01b28770d76d6ce0a177abc7623baa40ce273435e0d0013542cb4bb48dbeaba
    printf '%s  %s\n' "$reference_sha" "$reference" | sha256sum -c --quiet -
    if [[ ! -e "$archived_ref" ]]; then
      mkdir -p -- "$(dirname -- "$archived_ref")"
      ln -s -- "$reference" "$archived_ref"
    fi
    printf '%s  %s\n' "$reference_sha" "$archived_ref" | sha256sum -c --quiet -
    "$python_bin" -B "$audit/scripts/frozen_physics.py" "$repo" "$SLICES_UPSTREAM" "$GENERATION_JSON" \
      "$SLICES_NEQUIP_MODEL_S" "$SLICES_NEQUIP_MODEL_L" "$out/physics"
    "$python_bin" -B - "$out/physics/parity.json" <<'PY'
import json
import sys
from pathlib import Path

rows = json.loads(Path(sys.argv[1]).read_text())
assert len(rows) == 2
assert all(row["trace_equal"] and row["same_physical_count"] and row["cif_equal"] for row in rows), rows
print("PASS: same P96 trace, physical-evaluation count, and CIF bytes for both sample protocols")
PY
    ;;
esac
