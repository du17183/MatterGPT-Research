## Batch06-I05　条件分支交叉缝合 Cross-Stitch

Misra 等（2016）[Cross-stitch Networks for Multi-task Learning](https://arxiv.org/pdf/1604.03539)

第四层属性和晶系状态按每通道可学习 2×2 矩阵交叉混合，从单位矩阵起步。第 5 至 8 层共同处理交互结果。条件可能互相稀释。
首个实测变化在第 4 层。新增参数 2048，验证 NLL 0.422549。两套筛查带改变 6/48 个入槽位置上的文本。DEV_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I05/test.py 或 python -B I05/run.py cuda。所需输入见批次复现命令。
