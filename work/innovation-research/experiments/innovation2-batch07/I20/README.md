## Batch07-I20　前缀短程游走 Local Walk Features

Kipf 与 Welling（2016）[Semi-Supervised Classification with Graph Convolutional Networks](https://arxiv.org/pdf/1609.02907)

仅用读到的成对编号累积对称邻接阵，取端点的一阶重数、二跳覆盖及闭合游走数。自行实现因果游走特征，未运行整图 GCN。忽略平移，未闭合的端点对也可参与。
首个实测变化在第 5 层。新增参数 12920，验证 NLL 0.422794。两套筛查带改变 5/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I20/test.py 或 python -B I20/run.py cuda。所需输入见批次复现命令。
