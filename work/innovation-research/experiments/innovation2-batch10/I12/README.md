## Batch10-I12　跨深度动态限幅

Choi 等（2018）[PACT: Parameterized Clipping Activation for Quantized Neural Networks](https://arxiv.org/pdf/1805.06085)

第二层给第五层 FFN 残差产生八个随输入变化的对称截断阈值，软写回裁剪增量。只借鉴学习截断阈值，不量化权重。过强截断可能压制稀有事件。
首个实测变化在第 5 层。新增参数 4104，验证 NLL 0.451736。两套筛查带改变 10/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I12/test.py 或 python -B I12/run.py cuda。所需输入见批次复现命令。
