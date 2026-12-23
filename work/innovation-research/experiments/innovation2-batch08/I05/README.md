## Batch08-I05　局部旋转位置路径

Su 等（2021）[RoFormer: Enhanced Transformer with Rotary Position Embedding](https://arxiv.org/pdf/2104.09864)

第五层 Q 与 K 两两旋转，按头学习旋转增量，增量解码读取实际步号。W38 讨论过位置编码，本次验证在保留绝对位置的条件下小范围移植，不能归为新发明。
首个实测变化在第 5 层。新增参数 16，验证 NLL 0.422655。两套筛查带改变 16/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I05/test.py 或 python -B I05/run.py cuda。所需输入见批次复现命令。
