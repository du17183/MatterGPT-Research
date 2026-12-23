## Batch09-I15　跨层最小二乘重建残差

Monga 等（2019）[Algorithm Unrolling: Interpretable, Efficient Deep Learning for Signal and Image Processing](https://arxiv.org/pdf/1912.10557)

把当前层和四个历史状态投影到低维，以四步展开的带正则线性迭代近似拟合当前状态，把剩余信息写回。监督目标仍为 MLE，与相邻单步正交化不同，展开增加推理开销，没有改变物理求解器。
首个实测变化在第 6 层。新增参数 16400，验证 NLL 0.422745。两套筛查带改变 6/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I15/test.py 或 python -B I15/run.py cuda。所需输入见批次复现命令。
