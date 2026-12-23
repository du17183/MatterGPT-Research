## Batch10-I03　跨层共享非线性通道

Lan 等（2019）[ALBERT: A Lite BERT for Self-supervised Learning of Language Representations](https://arxiv.org/pdf/1909.11942)

第二至六层复用同一非线性瓶颈，以共享权重重复写回。仅绑定新增分支，区别于各层单独适配或共享随机基。调用次数增加。
首个实测变化在第 2 层。新增参数 24600，验证 NLL 0.451002。两套筛查带改变 15/48 个入槽位置上的文本。NOT_SELECTED。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I03/test.py 或 python -B I03/run.py cuda。所需输入见批次复现命令。
