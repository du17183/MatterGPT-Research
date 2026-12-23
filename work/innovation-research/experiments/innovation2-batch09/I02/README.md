## Batch09-I02　Hadamard 因子值写入

Hyeon-Woo 等（2021）[FedPara: Low-Rank Hadamard Product for Communication-Efficient Federated Learning](https://arxiv.org/pdf/2108.06098)

第五层以两份独立因子积的逐元素乘积构造 V 更新矩阵。复用矩阵参数化，无联邦训练。与块对角更新不同，两个方向均需学习。
首个实测变化在第 5 层。新增参数 8192，验证 NLL 0.422771。两套筛查带改变 0/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I02/test.py 或 python -B I02/run.py cuda。所需输入见批次复现命令。
