## Batch07-I02　分块高秩共享更新 Block MoRA

Jiang 等（2024）[MoRA: High-Rank Updating for Parameter-Efficient Fine-Tuning](https://arxiv.org/pdf/2405.12130)

第五层将状态分成 16 个 32 维组，用一个共享方阵分别更新值通路，合成块对角映射。修改内部 V，有效秩不受单个方阵维数限制，块间共享可能过强。
首个实测变化在第 5 层。新增参数 1024，验证 NLL 0.422454。两套筛查带改变 3/48 个入槽位置上的文本。NOT_SELECTED。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I02/test.py 或 python -B I02/run.py cuda。所需输入见批次复现命令。
