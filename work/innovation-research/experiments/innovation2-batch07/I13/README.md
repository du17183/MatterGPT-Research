## Batch07-I13　跨深度头协方差 Depth Head Correlation

El-Nouby 等（2021）[XCiT: Cross-Covariance Image Transformers](https://arxiv.org/pdf/2106.09681)

第六层查询头和第三层输出头计算归一化相关矩阵，回读第二层头响应。受跨维注意力启发，只在同一时刻跨层对齐，不用未来信息。头语义可能没有对应关系。
首个实测变化在第 6 层。新增参数 16，验证 NLL 0.422787。两套筛查带改变 0/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I13/test.py 或 python -B I13/run.py cuda。所需输入见批次复现命令。
