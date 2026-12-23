set -euo pipefail
export T=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
cd "$T"
export R=$(cd ../.. && pwd)
export X=$R/slices-inverse-generation S=$R/outputs/B3_Special_20261218 E=$R/work/innovation-research/experiments
export A=$X/archive/project/experiments V=$X/recovery_assets/restored/experiments
export U=$(echo "$V"/P116_*) F=$(echo "$A"/P115_*) PY=$E/innovation2-b3-baselines-wave44/env/E1/bin/python
export RT=/home/research-user/.cache/codex-runtimes/codex-primary-runtime/dependencies SK=/home/research-user/.codex/plugins/cache/openai-primary-runtime/presentations/26.1215.10148/skills/presentations
export PATH=$R/work/tex-bootstrap/install/.TinyTeX/bin/x86_64-linux:$PATH
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 BLIS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1
mkdir -p logs config raw results build figures figure_data figure_sources
export TMPDIR=$T/build TEXMFVAR=$T/build/texvar MPLCONFIGDIR=$T/build/mpl XDG_CACHE_HOME=$T/build/cache
export DPY=$RT/python/bin/python
