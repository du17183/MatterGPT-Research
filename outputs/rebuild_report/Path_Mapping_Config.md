# 源码位置与数据路径映射

旧路径为 `/mnt/datasets-livsyn/dxl/slices_inverse_generation/`，在本机检查时缺失。新项目根为 `/PROJECT_ROOT/slices-inverse-generation`。

| 组件或资产 | 新项目根下的路径或入口 |
| --- | --- |
| MatterGPT | 官方 fetch 的 `local_runs/run-fetch-resumed/assets/SLICES-v4.0.2/MatterGPT/1_train_generate/model.py` |
| Tokenizer / Vocabulary | `archive/project/experiments/P100_node_identity_reference_query/manifests/vocabulary.json` |
| C2 | `archive/project/experiments/P30_constrained_curriculum/src/mask30.py`。策略 4 Grammar 见 `archive/project/p15_20261122/src/constraints.py`。 |
| P96 | `archive/project/experiments/P96_component_aware_backend_repair/src/reconstruction_backend.py` |
| D01 | `archive/project/experiments/P348_P352_structure_aware_differentiation/src/algebra.py` |
| B3 | `archive/project/experiments/P401_P406_ordered_fp64_algorithm_refinement/src/objective_budget_validated.py`，原 C 归约见 P348–P352 的 `src/batch_reduce.c` |
| D4 | `archive/project/experiments/P111_diversity_preserving_generation/src/select111.py` |
| 代理评价 | `archive/project/scripts/property_proxy.py`，D4 代理流程见 P111 的 `src/property111.py` 与 P110 的 `properties110.py` |
| 公开复算和冒烟 | `scripts/rebuild_new_server.sh`，P445 适配器位于 `archive/project/experiments/P443_P445_final_repository_audit/scripts/` |
| 论文真实源包 | `recovery_assets/extracted/thesis-latex/manuscript`。完整交付位于 `recovery_assets/extracted/thesis-complete/thesis_final_revision2`。 |

私有原包分别存放于 `recovery_assets/base/`、`recovery_assets/supplement/` 和 `recovery_assets/thesis/`。每包独立解包，合并根为 `recovery_assets/restored/`。原绝对路径留在历史收据内，本机分析将旧根下的相对路径映射到合并根。P96 入口接受 `SLICES_UPSTREAM`、`GENERATION_JSON`、`SLICES_NEQUIP_MODEL_S` 和 `SLICES_NEQUIP_MODEL_L`。

合并时 16 个重复路径内容一致。三份公开权重及两份原 NequIP 势通过已校验的相对链接映射到旧项目约定位置。官方 P96 和 D4 分别通过本地链接取得元素参考能与原训练划分。两者的源字节已校验。

C2 入口的通配路径碰到两个 P30 历史目录。本机 `.rebuild_local/python-with-frozen-mask` 为原入口指定组件注册表中的准确模块路径。小型候选池的 P96 每条候选由独立进程运行，符合原后端初始化改变进程内力势计划的行为。运行目录保留适配差异。

[路径来源与哈希](evidence/frozen-source-closure.log) · [重复路径对账](evidence/recovery-duplicates.csv)
