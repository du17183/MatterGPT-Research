## Batch09-I03　反射链键适配

Yuan 等（2024）[Bridging the Gap Between Low-Rank and Orthogonal Adaptation via Householder Reflection Adaptation](https://arxiv.org/pdf/2405.17484)

在第五层的 K 入缓存前串联八个 Householder 反射，成对同向初始化，仅旋转键。Q 不随之旋转，故改变匹配，单键模长不变。整体 512 维正交不能保证每头范数不变。
首个实测变化在第 5 层。新增参数 4096，验证 NLL 0.422240。两套筛查带改变 18/48 个入槽位置上的文本。DEV_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I03/test.py 或 python -B I03/run.py cuda。所需输入见批次复现命令。
