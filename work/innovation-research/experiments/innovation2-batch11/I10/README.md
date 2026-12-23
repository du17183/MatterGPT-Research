## Batch11-I10　反事实平均表示约束

Gal 与 Ghahramani（2015）[Dropout as a Bayesian Approximation: Representing Model Uncertainty in Deep Learning](https://arxiv.org/pdf/1506.02142)

同一激活下计算六个偏置分支平均响应，使其接近停止梯度的无偏置表示。只在单层内计算平均，避免六次完整生成。该局部一致性为自拟约束，可能压制探索。
首个实测变化在第 4 层。新增参数 24744，验证 NLL 0.519563。两套筛查带改变 8/48 个入槽位置上的文本。DEV_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I10/test.py 或 python -B I10/run.py cuda。所需输入见批次复现命令。
