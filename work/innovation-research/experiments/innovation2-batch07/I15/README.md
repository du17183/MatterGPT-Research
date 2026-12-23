## Batch07-I15　沿深度循环融合 Depth GRU

Cho 等（2014）[Learning Phrase Representations using RNN Encoder–Decoder for Statistical Machine Translation](https://arxiv.org/pdf/1406.1078)

第 2 至 6 层依深度更新同一 GRU，以 32 维门控记忆注回第六层。不是时间轴前缀分类。深度次序依赖可能引入迟滞。
首个实测变化在第 6 层。新增参数 39648，验证 NLL 0.422485。两套筛查带改变 6/48 个入槽位置上的文本。NOT_SELECTED。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I15/test.py 或 python -B I15/run.py cuda。所需输入见批次复现命令。
