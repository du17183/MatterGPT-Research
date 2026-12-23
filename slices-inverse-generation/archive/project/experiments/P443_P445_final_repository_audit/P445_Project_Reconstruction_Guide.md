# 从 GitHub 恢复项目

使用 GitHub main 克隆，先读取当前项目重建等级与冻结源索引。应把所有实际输出写入空目录。代码入口保持 C2、P96、D01、B3 和 D4 的独立身份。

## CPU 核验

1. 安装 Python 3.10.12，建立独立环境。使用官方 CPU wheel 安装 torch 2.9.0+cpu，按已验证的 CPU 依赖锁恢复其余版本。
2. 用 python -B tests/test_cpu.py 检查 C2/D4。用 python -B scripts/replay_p115.py 重算公开 D4 选择及论文主要表值。
3. 将 SLICES v4.0.2 固定到 94ef8e079b69c37138159805e3c701b8df87a5d7，完整展开 src/slices 与 MatterGPT/1_train_generate。用原生依赖身份表核对 GFN-FF 和原物理符号库。
4. 用 restore_frozen_assets.sh 从 GitHub Release 取得三份 MLE 权重并核验 SHA256。CPU smoke 使用空 CUDA_VISIBLE_DEVICES、单线程 BLAS 和显式资产目录。frozen_generation.py 对公开预封存请求使用真实 MatterGPT 和 C2 合法掩码。
5. verify_rebuild.py 可检查 B3 原 C 数值、预算边界与日志事务恢复，也可在新空目录用冻结脚本重画 P410 图与表。输出 PNG/PDF/SVG 的编码与时间元数据可因环境而变化。数据按单元格核对。

## 完整重建资产

P96 启动前准备经 SHA256 核验的 NequIP OAM-S / OAM-L 0.1 CPU TorchScript 文件。原资产 SHA 在 P444_Model_Weight_Manifest.csv；官方源包见 Zenodo 18775904。在官方包可取时，使用 NequIP 0.17.1、Torch 2.9.0 CPU 的源码编译入口生成兼容工件，并做终点回归。原冻结 CPU TorchScript 若需逐位比较，使用受控访问的原文件。当前执行环境的官方文件/API 访问曾返回 403。

用 frozen_physics.py 传入新生成的 SLICES、显式 S/L 势文件和空结果目录，分别记录 P96/D01 与 P96/B3 的 Native/Hard。计算代理性质还需独立恢复签名的 HTS ALIGNN 权重、OAM-L 和元素参考能合同。代理结果与 DFT 分开。全量论文复跑还需按数据清单恢复 P116 真实候选池、P406 持出组成、P410 原始作业与代理输出。

P115 数据包可在空目录下载，然后按 Release SHA256SUMS 校验。原研究中 P410 目标是 P116 的子集。正式可复现等级、论文稿件边界及待恢复项见 P445_Final_Repository_Status.md 和阻塞表。
