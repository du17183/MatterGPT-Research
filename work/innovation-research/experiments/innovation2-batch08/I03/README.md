## Batch08-I03　分组 K/V 汇聚

Ainslie 等（2023）[GQA: Training Generalized Multi-Query Transformer Models from Multi-Head Checkpoints](https://arxiv.org/pdf/2305.13245)

第六层每两个头共享 K 和 V 均值，学习原头与组中心的插值。测试共享偏置，缓存仍为八头，不主张节省显存。
首个实测变化在第 6 层。新增参数 16，验证 NLL 0.422766。两套筛查带改变 20/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I03/test.py 或 python -B I03/run.py cuda。所需输入见批次复现命令。
