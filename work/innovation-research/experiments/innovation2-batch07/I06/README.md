## Batch07-I06　阶梯旁路 Ladder Side Network

Sung 等（2022）[LST: Ladder Side-Tuning for Parameter and Memory Efficient Transfer Learning](https://arxiv.org/pdf/2206.06522)

第 2 至 5 层各取压缩状态，与窄旁路逐层插值，第五层注回主干。不是全模型替换。窄路径可能丢失早期精细信息。
首个实测变化在第 5 层。新增参数 62651，验证 NLL 0.422521。两套筛查带改变 6/48 个入槽位置上的文本。NOT_SELECTED。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I06/test.py 或 python -B I06/run.py cuda。所需输入见批次复现命令。
