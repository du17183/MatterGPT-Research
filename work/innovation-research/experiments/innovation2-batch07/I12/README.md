## Batch07-I12　增广张量融合 Augmented Tensor Fusion

Zadeh 等（2017）[Tensor Fusion Network for Multimodal Sentiment Analysis](https://arxiv.org/pdf/1707.07250)

第五层两塔分别压缩到八维，加常数 1 后外积，包含单分支项和交互项再分写两塔。未复用词表双线性读出。外积可能放大条件偏差。
首个实测变化在第 5 层。新增参数 92176，验证 NLL 0.422379。两套筛查带改变 10/48 个入槽位置上的文本。DEV_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I12/test.py 或 python -B I12/run.py cuda。所需输入见批次复现命令。
