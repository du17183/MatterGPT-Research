# 新机运行指南

本页命令在项目根执行。官方入口要求结果目录尚未创建。已验收的公开资产目录为 `local_runs/run-fetch-resumed/assets`，私有恢复合并根为 `recovery_assets/restored`。

## 环境与公开验证

```bash
cd /PROJECT_ROOT/slices-inverse-generation
git describe --tags --exact-match
source .rebuild_local/activate-cpu.sh
python -m pip check
tag=$(date +%Y%m%d-%H%M%S)
bash scripts/rebuild_new_server.sh verify "local_runs/verify-$tag"
```

CPU 环境已建好。如需另建隔离环境，使用工作区自带的 uv 和官方锁定依赖。官方 PyTorch 索引提供 CPU wheel，锁文件中的其余包来自 PyPI。原安装器曾因元数据及其构建依赖失败，本机使用更新的 pip 和 uv 安装相同目标版本。

```bash
workspace=$(dirname "$PWD")
tools="$workspace/work/uv-bootstrap"
export UV_PYTHON_INSTALL_DIR="$tools/python" UV_CACHE_DIR="$tools/cache"
uv="$tools/uv-x86_64-unknown-linux-gnu/uv"
py310=$("$uv" python find --managed-python 3.10)
"$py310" -m venv ".venv-rebuild-$tag"
py="$PWD/.venv-rebuild-$tag/bin/python"
"$py" -m pip install --upgrade --index-url https://pypi.org/simple pip
"$py" -m pip install --no-deps --index-url https://download.pytorch.org/whl/cpu 'torch==2.9.0+cpu'
"$uv" pip install --python "$py" --default-index https://pypi.org/simple \
  --index https://download.pytorch.org/whl/cpu --index-strategy unsafe-best-match -r environment/rebuild-cpu.lock
"$py" -m pip check
```

## 获取权重与 CPU 生成

本机已经下载并核验公开资产。需要重新获取时，单独执行标准 fetch 或对已有下载使用续传入口。

```bash
source .rebuild_local/activate-cpu.sh
bash scripts/rebuild_new_server.sh fetch "local_runs/fetch-$tag"
```

```bash
bash .rebuild_local/fetch-with-resume.sh local_runs/run-fetch "local_runs/fetch-resumed-$tag"
```

```bash
fetch="$PWD/local_runs/run-fetch-resumed"
export SLICES_UPSTREAM="$fetch/assets/SLICES-v4.0.2"
export MATTERGPT_WEIGHTS="$fetch/assets/weights"
export PYTHON_BIN="$PWD/.rebuild_local/python-with-frozen-mask"
bash scripts/rebuild_new_server.sh cli-smoke "local_runs/generation-$tag"
```

只运行一条冻结 C2 请求时使用本机请求适配器。适配器从 P116 Pilot 请求带接收真实组成、形成能和冻结随机流。

```bash
one="$PWD/local_runs/c2-single-$tag"
python -B .rebuild_local/prepare-cpu-requests.py "$one" --seed 9301 --candidates 1
python -B .rebuild_local/run-with-frozen-mask.py "$one/frozen_cpu_requests.py" \
  "$PWD" "$SLICES_UPSTREAM" "$MATTERGPT_WEIGHTS" "$one/generation.json"
```

## 私有 Release 与原件验证

在本机已保留原包和合并根。新增下载时按 Release 分开目录，并在空目录运行。GitHub 设备授权由账号所有者在 GitHub 页面完成。

```bash
source .rebuild_local/activate-cpu.sh
gh auth status
private=du17183/slices-inverse-generation-recovery
new="local_runs/private-$tag"
mkdir -p "$new"/{base,supplement,thesis}
gh release download recovery-20261210 --repo "$private" --dir "$new/base"
gh release download recovery-supplement-20261210 --repo "$private" --dir "$new/supplement"
gh release download thesis-r2-20261210 --repo "$private" --dir "$new/thesis"
(cd "$new/base" && sha256sum -c SHA256SUMS)
(cd "$new/supplement" && sha256sum -c RELEASE_SHA256SUMS && /usr/bin/python3 -B verify_backup.py .)
(cd "$new/thesis" && sha256sum -c RELEASE_SHA256SUMS)
```

校验通过后，`.rebuild_local/extract_verified.py <归档> <新目录>` 分包提取。`.rebuild_local/assemble-recovery.py <新合并根> <重复路径 CSV> <各解包目录...>` 合并。两条命令使用系统 Python 3.12。当前根的基础成员校验可单独重跑。

```bash
/usr/bin/python3 -B recovery_assets/verify_restored.py recovery_assets/restored
```

## P96、B3 与 D4

```bash
export GENERATION_JSON="$PWD/local_runs/generation-$tag/generation.json"
export SLICES_NEQUIP_MODEL_S="$(find "$PWD/recovery_assets/extracted/base-combined" -name '*OAM-S-*.pth' -print -quit)"
export SLICES_NEQUIP_MODEL_L="$(find "$PWD/recovery_assets/extracted/base-combined" -name '*OAM-L-*.pth' -print -quit)"
bash scripts/rebuild_new_server.sh p96-smoke "local_runs/p96-$tag"
```

小规模端到端入口先完成 1 条再完成 8→3 候选池。每条使用形成能条件，参考带隙留给后端评价。新结果有生成、重建、评价、指纹、D4 原因及最终输出收据。

```bash
bash .rebuild_local/run-pipeline-smoke.sh local_runs/run-fetch-resumed "local_runs/pipeline-$tag"
```

该入口按 `reconstruct`、`p0`、`alignn`、`select` 调用 `.rebuild_local/local-candidate-pool.py`。单个 B3 结构可为 `reconstruct` 提供上述单请求 JSON 和 `--candidates 1`。D4 从同一次真实管线的三类评价和指纹构建候选池，最终调用冻结 P111 选择逻辑。

```bash
single="$PWD/local_runs/b3-single-$tag"
python -B .rebuild_local/local-candidate-pool.py reconstruct "$single" --upstream "$SLICES_UPSTREAM" \
  --model-s "$SLICES_NEQUIP_MODEL_S" --model-l "$SLICES_NEQUIP_MODEL_L" \
  --generation "$one/generation.json" --candidates 1
```

## P116、P406、P410 与公开图表

```bash
source .rebuild_local/activate-cpu.sh
p116="$PWD/recovery_assets/restored/experiments/P116_independent_target_generalization"
python -B .rebuild_local/replay_original_p116.py "$p116" "local_runs/p116-$tag.json"
python -B .rebuild_local/replay_original_p406.py recovery_assets/extracted/base/p406-paired-results "local_runs/p406-$tag"
python -B .rebuild_local/replay_original_p410.py recovery_assets/extracted/base/p410-formal-results \
  "local_runs/p410-$tag.json" --p116 "$p116"
python -B .rebuild_local/replay_public_metrics.py "local_runs/public-metrics-$tag.json"
```

官方 `verify` 会生成 12 张图和 15 张表。图位于该运行的 `replay/P410/figures`，表位于 `replay/regenerated_tables`。

## 论文编译

```bash
workspace=$(dirname "$PWD")
tex="$workspace/work/tex-bootstrap"
export TEXROOT="$tex/install/.TinyTeX"
export TEXMFHOME="$tex/texmf-home" TEXMFVAR="$tex/texmf-var" TEXMFCONFIG="$tex/texmf-config"
export XDG_CACHE_HOME="$tex/cache"
build="local_runs/thesis-$tag"
cp -a recovery_assets/extracted/thesis-latex "$build"
bash "$build/tools/build_pdf.sh"
pdfinfo "$build/pdf/thesis_revision2.pdf"
```

原 PDF、可编辑 Word、LaTeX 包与证据矩阵的位置见 [论文恢复记录](Thesis_Recovery_Status.md)。GPU 功能实测见 [GPU 记录](GPU_Smoke_Results.md)。
