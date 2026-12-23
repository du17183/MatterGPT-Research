# MatterGPT / SLICES 新机验收

**PUBLIC_CPU_REBUILD_GO。** 公开 CPU 的 verify、fetch 和真实 cli-smoke 已完成。原入口的下载调用使用基于 GitHub 签名链接的分段续传，原脚本的 SHA256 与上游固定提交检查均通过。

本机项目根为 `/PROJECT_ROOT/slices-inverse-generation`，固定标签为 `new-server-rebuild-20261210-v2`，提交为 `2d6997998dbd9abfc72d74a716874d48c7a516f9`。

| 验收项 | 状态 | 实测范围 |
| --- | --- | --- |
| L1 核心代码 | READY | 冻结标签、Git 树、C2、B3、P96、D01、D4 和 79 条冻结源闭包核验通过 |
| L2 CPU 环境 | READY | `.venv-rebuild`、单线程 BLAS、GFN-FF、B3 C 编译和 NequIP CPU。代理环境为 `.venv-alignn`。 |
| L2 GPU 环境 | READY | `.venv-gpu` 上 RTX 4090 的真实 FP32、BF16、三份冻结权重及 10 条请求 |
| L3 端到端 | READY | CPU 三权重真实生成、P96 Native/Hard、真实 OAM-L/ALIGNN、最小候选池和 8→3 全链 |
| L4 公开结果复算 | READY | Level A，P115 选择与 P410 12 张图、15 张表 |
| L4 原始数据统计复算 | READY | Level B，P116/P406/P410 按原始请求、收据、真实 CIF 和冻结统计复算 |
| L4 正式实验资产恢复 | READY | 已发布私有包 32 个附件、公开包 7 个附件核验通过，合并根覆盖 78,381 个原始路径 |
| L4 小规模真实运行 | READY | Level C，CPU/GPU C2、两类 P96/B3 技术用例及完整候选池 |
| L4 全量正式实验复跑 | NOT_RUN | Level D |
| L4 论文文件恢复 | READY | R2 原始 81 页 PDF、可编辑 Word、独立 LaTeX 源包、模板、图表、文献、证据矩阵和修订记录 |
| L4 LaTeX 编译 | READY | 隔离 TeX Live 2026 以原脚本生成 81 页，并通过图标签、参考文献和交叉引用检查 |

8→3 管线得到 8 个合理 CIF，去重后 6 个，D4 选出 3 个不同结构。P116 改善 **20.67 个百分点**。P406 Native/Hard 分别降时 **7.05%/5.14%**，各 **51/51** 轨迹及 CIF 字节一致。P410 保留固定资源重放吞吐 **70.50 → 52.92**，152 秒预算产出 **176 → 138**。

本机使用 Python 3.10.22 与 GCC 13.3 的隔离环境。C2 本地路径适配指定仓库组件注册表中的原模块。B3 小型候选池为每条候选创建独立进程。Git 跟踪文件的差异为空。跨机器的 P406 单例在 Stage 2 初值与边界处出现首个可定位差异，产物可按结构容差匹配。历史 C2、B3、D4 算法和所有裁决均从冻结源恢复。

[运行指南](NEW_MACHINE_QUICKSTART.md) · [校验范围](SHA256_Verification_Report.md) · [已知缺项](Remaining_Blockers.md)
