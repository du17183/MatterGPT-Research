# Materials Inverse Generation Research

[中文](README_CN.md) · [Algorithm index](docs/algorithm_catalog.md) · [Thesis evidence](docs/thesis_evidence.md) · [Restore](Repository_Restore_Guide.md)

A syntactically plausible crystal sequence can still reference a missing atom. A well-formed graph can still be expensive to reconstruct. This private research archive follows both failure modes from generation to evaluated structures. Historical negative results remain available.

MatterGPT predicts SLICES tokens autoregressively. Experimental prompts can contain atomic declarations, ordering and symmetry information. SLICES turns a checked periodic graph into a 3D structure. Property hits use frozen predictors. Independent physical checks cover a narrower population.

## Two research contributions

* [C2](slices-inverse-generation/archive/project/experiments/P30_constrained_curriculum/src/mask30.py) tracks declared nodes, endpoint references and remaining coverage. A length lower bound controls the next-token mask and EOS eligibility.
* [B3](slices-inverse-generation/archive/project/experiments/P401_P406_ordered_fp64_algorithm_refinement/src/kernel.py) batches geometric evaluation across perturbed points while keeping each FP64 reduction ordered. Gradients are scattered back by coordinate index. Strict runs reserve physical calls before evaluation.

~~~mermaid
flowchart TD
  A[Composition and property conditions] --> B[MatterGPT autoregressive logits]
  B --> C[C2 endpoint and coverage mask]
  C --> D{EOS allowed and sampled?}
  D -->|No| E[Advance graph state and KV cache]
  E --> B
  D -->|Yes| F[SLICES and native checks]
  F --> G[B3 ordered batched perturbations]
  G --> H[Reconstruction and relaxation]
  H --> I[E3 matching and proxy evaluation]
  I --> J[D4 quality filter and MaxMin]
~~~

## Results and boundaries

|Question|Historical result|Comparison|
|---|---|---|
|P116 reasonable CIFs|2,130 → 2,765 of 3,072, +20.67 pp|128 targets, three checkpoints, eight proposals|
|B3 total reconstruction time reduction|7.05% native, 5.14% strict|P406 vs serial D01, 58 compositions|
|Reuse variant vs resident SciPy workers|6.16%, 4.44%|W46, 84 compositions, three rounds|
|D4 mean distance within a composition|+52.60%|P116 paired D vs C under C2|
|P410 unique reasonable CIFs/min|70.50 → 52.92|Joint change. With C2 fixed, 46.94 → 52.92|

The 28.07% timing improvement concerns fixed geometric calls only. See [evidence](docs/thesis_evidence.md) for tuned array, same-kernel callback and I11 controls.

## Quick start

Use Git, GCC and CPython 3.10 on Linux. Start from a clean checkout. After dependency installation the tests and replays require no downloads, GPU, datasets or weights.

~~~bash
python3 scripts/verify_tree.py
python3 -I scripts/recheck.py
python3.10 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
PY="$(command -v python)" bash scripts/reproduce.sh
~~~

## Training, inference and 3D reconstruction

Consult the [environment matrix](docs/environment_setup.md), [data layout](docs/dataset_guide.md) and [checkpoint guide](docs/model_checkpoints.md). With authorized assets restored, follow the [dual-property training script](vendor/SLICES-v4.0.2/MatterGPT/1_train_generate/5_train_eform_bandgap.sh), [original sampler](vendor/SLICES-v4.0.2/MatterGPT/1_train_generate/generate.py), [aligned P116 inference](slices-inverse-generation/archive/project/experiments/P116_independent_target_generalization/src/run116_aligned.py) and [single-to-pool reconstruction](slices-inverse-generation/.rebuild_local/run-pipeline-smoke.sh). The [reproduction guide](docs/reproduction_guide.md) separates historical launchers from portable tests.

## Research archive

[Full catalogue](Complete_Algorithm_Catalog.csv) · [P, Q, W and batches](docs/experiment_history.md) · [220 prototypes](results/Batch01_11_220.csv) · [Negative results](docs/failed_experiments.md) · [Sources and citation](docs/third_party_dependencies.md) · [Limitations](Missing_Assets.md)

Each phase retains its original scope. R5 combines multiple source trees and has no verified single historical commit. Large assets, university materials, commercial fonts and original Git history require separate recovery.
