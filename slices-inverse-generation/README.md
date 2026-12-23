# SLICES-based Inverse Crystal Structure Generation with MatterGPT

[中文](README_CN.md) · [English](README_EN.md) · [CPU reproduction](docs/reproducibility.md) · [Experiment registry](docs/experiment_registry.md) · [Negative results](docs/negative_results.md)

This research archive explores computer-science algorithms for conditional inverse crystal generation. It uses a MatterGPT Transformer to generate SLICES strings, then reconstructs and evaluates fixed-composition candidates. The archived studies cover baselines, architecture and objective experiments, constraints, inference scheduling, and negative results. The original release documents the system through P115.

## Project recovery and publication status

The two frozen contributions are C2 dynamic periodic-topology constrained autoregressive decoding and B3 ordered FP64 finite differences with physical-evaluation accounting. The validation reports also identify the roles of SLICES, MatterGPT, D01 root-path reuse, the P96 reconstruction backend, D4 quality filtering with MaxMin, and ALIGNN proxy evaluation.

| Frozen study | Observed evidence |
| --- | --- |
| P116 | 128 targets and three MLE checkpoints, reasonable CIF yield +20.67 percentage points |
| P406 | 58 held-out compositions, P96 time −7.05% Native and −5.14% Hard, 51/51 identical trajectories and 51/51 identical CIF files |
| P410 | C2 reasonable CIF yield +24.48 percentage points, B3 P96 time −7.04% for C0 and −10.93% for C2, separate fixed-resource throughput replay |
| P415 | Adaptive B3+D4 selection STOP |
| P416–P437 | All 20 research directions archived, frozen B3 remains the production baseline |
| P442 | Further B3 execution variants INCONCLUSIVE |

The practical rebuild entry point is the [project recovery guide](docs/project_reconstruction_20261210.md). It specifies pinned upstream code, a verified CPU environment, the already released checkpoints and a technical smoke test. Formal raw assets and some force/evaluation dependencies require separately authorized restoration. See the [rebuild report](archive/project/experiments/P443_P445_final_repository_audit/P444_Rebuild_Readiness_Report.md), [dependency and data manifests](archive/project/experiments/P443_P445_final_repository_audit), and the [published file SHA256 list](manifests/P445_Public_Changes.sha256). Broader limitations apply to proxy quantities and original CUDA/CPU timing. The [chapter 3 evidence map](docs/thesis_chapter3_evidence.md) links the frozen C2 evidence. The B3 and integration text is linked by the original Chapter 4 and Chapter 5 records.

The Git layout keeps historical snapshots under archive/project/experiments and archive/early, project entry points in scripts and src, methods and thesis indexes in docs, version records in environment and manifests, and model bytes on verified GitHub Releases. Older hash manifests belong to their historical commits.

[P416–P437 archive](archive/project/experiments/P416_P437_b3_algorithm_enhancement_discovery/README.md) · [All 20 direction outcomes](archive/project/experiments/P443_P445_final_repository_audit/P445_P416_P437_Direction_Audit.csv) · [P443–P445 audit](archive/project/experiments/P443_P445_final_repository_audit/P445_README.md)

## Frozen C2 + B3 system and thesis evidence

C2 and B3 are the two frozen algorithm contributions. The P407–P410 four-arm integration uses 32 targets from the archived P116 test set and three frozen checkpoints. Current P96 reconstruction times come from paired CPU runs. Equal-budget and end-to-end throughput are explicitly labeled as service-time replay. D4 remains the fixed selection module.

[Experiment archive](archive/project/experiments/P407_P410_final_system_integration_and_thesis_freeze/README.md) · [Thesis Chapter 5](archive/project/experiments/P407_P410_final_system_integration_and_thesis_freeze/P410_final_thesis_experiments/P410_Thesis_Chapter_5.md) · [Public SHA256](archive/project/experiments/P407_P410_final_system_integration_and_thesis_freeze/PUBLIC_SHA256SUMS)

## B3 execution optimization (P438–P442)

CPU-only profiling, workspace reuse, ordered perturbation threading, and strict metric term reuse were tested against the frozen B3 implementation. The decision is archived as P442 INCONCLUSIVE.

[Experimental evidence](archive/project/experiments/P438_P442_b3_execution_optimization/README.md) · [Decision](archive/project/experiments/P438_P442_b3_execution_optimization/P442_GO_STOP_Decision.md) · [Public SHA256](archive/project/experiments/P438_P442_b3_execution_optimization/PUBLIC_SHA256SUMS)

## Exploratory D4 scheduling (P411–P415)

On the 32-target development replay, an oracle with access to complete outcomes could reduce P96 reconstruction service time by 58.17%. The tested policies with access to completed candidates all missed the diversity guard. C2 and B3 remain the two frozen contributions, with full D4 used for candidate selection.

[Experimental evidence](archive/project/experiments/P411_P415_B3_adaptive_D4_joint_optimization/README.md) · [Decision](archive/project/experiments/P411_P415_B3_adaptive_D4_joint_optimization/P415_final_contribution_decision/P415_GO_STOP_Decision.md) · [Public SHA256](archive/project/experiments/P411_P415_B3_adaptive_D4_joint_optimization/PUBLIC_SHA256SUMS)

## P115 generation and selection system

**MLE + C2 + D4** uses fixed model weights. C2 controls legal tokens, node references, coverage and EOS under a finite token budget. It generates eight candidates. D4 filters candidates using the frozen quality rule, retains the highest-ranked eligible candidate, and then chooses candidates by MaxMin structural distance. It uses quality-order fallback when the eligible set cannot fill three output slots.

[P115 decision](artifacts/final_results/P115/reports/P115_GO_STOP_Decision.md) · [C2](docs/methods/c2.md) · [D4](docs/methods/d4.md) · [B2 scheduler](docs/inference/b2.md)

| P115 arm | Reasonable CIF rate | Unique valid structure rate | Mean same-composition fingerprint distance | Joint proxy hit |
| --- | ---: | ---: | ---: | ---: |
| C0 + D2 | 89.53% | 64.10% | 0.04627 | 69.87% |
| C0 + D4 | 89.53% | 71.69% | 0.08433 | 69.76% |
| C2 + D2 | 99.79% | 74.04% | 0.05197 | 77.88% |
| C2 + D4 | 99.79% | 82.16% | 0.09292 | 77.78% |

P115 compares 104 fixed-composition targets and three frozen checkpoints, with 936 output slots per arm. C2 raises reasonable CIF yield before selection from **76.20% to 92.79%**. D4 in the C2 pool increases mean fingerprint distance by **78.79%** and unique valid structure rate by **8.12 percentage points**, passing the four prespecified same-pool quality guards. Deduplication across training checkpoints gives **590 → 656** unique valid CIFs in the C2 pool. The adjusted analysis did not establish a positive interaction between the two components.

These results apply to the studied target panel and frozen checkpoints. Property matches are proxy evaluations. The P115 table by itself leaves external generalization, DFT physical quality and C2 end-to-end acceleration open. See the independent P116 follow-up below.

## Independent validation and thesis algorithms

- **C2 — Dynamic periodic-topology constrained autoregressive decoding.**
  P116 uses 128 distinct reduced-composition conditions, three frozen checkpoints, and 3,072 requests per decoder. The reasonable-CIF rate increased from **69.34% to 90.01%**. In the audited previously unseen composition subset, the improvement was **16.86 percentage points** (95% CI [12.50, 21.61]). This is structure/proxy evidence from the fixed target window. [P116 decision](archive/project/experiments/P116_independent_target_generalization/reports/P116_GO_STOP_Decision.md)
- **B3 — Solver-semantics-preserving ordered batched FP64 finite differences.**
  On 58 independently held-out compositions, full P96 reconstruction time fell **7.05%** (95% CI [3.30%, 10.33%]) under native stopping and **5.14%** (95% CI [0.58%, 9.67%]) under a strict physical-evaluation cap. Each protocol preserved **51/51** Stage 2 trajectories and **51/51** written CIFs byte-for-byte. Seven requests returned parameterized families. These timings come from the frozen CPU environment. [Thesis Chapter 4](archive/project/experiments/P401_P406_ordered_fp64_algorithm_refinement/P406_final_algorithm_and_thesis/P406_Thesis_Chapter_4.md) · [Algorithm definition](archive/project/experiments/P401_P406_ordered_fp64_algorithm_refinement/P406_final_algorithm_and_thesis/P406_Final_Algorithm_Definition.md)
- **System modules.** D4 applies quality filtering and MaxMin candidate selection. D01 shares ordered root paths in geometry reconstruction. Both appear in the research archive with their original roles.

[Research update and reproduction scope](docs/research_update_20261209.md) · [Incremental file manifest](manifests/GitHub_Sync_Manifest.csv)

## Reproduce from a clone

```bash
python -m pip install -r environment/replay-requirements.txt
python -B tests/test_cpu.py
python -B scripts/replay_p115.py
sha256sum -c --quiet manifests/P445_Public_Changes.sha256
```

The replay uses released candidate scores and distance matrices with the frozen D2/D4 source. It checks the chosen outputs, main table, paired intervals and quality guards without model inference. The exact frozen MLE weights are in the [P115 checkpoint Release](https://github.com/du17183/slices-inverse-generation/releases/tag/p115-mle-weights-v1). See the [scope and asset restoration notes](docs/reproducibility.md).

## Research history and terms

[Timeline](docs/research_timeline.md) · [Decision index](docs/research_decisions.md) · [Negative results](docs/negative_results.md) · [Prompts](docs/prompts/INDEX.csv) · [Research limitations](docs/research_limitations.md)

The Git tree preserves historical source organization under `archive/`. Public copies can replace deployment identifiers with documented placeholders. Source headers and component licenses apply to third-party materials. The repository adds no blanket license for original code, prompts, data, or trained assets. See the [license audit](LICENSE_AUDIT.md) and [asset manifest](manifests/PUBLIC_ASSET_INVENTORY.csv) for file-specific provenance.
