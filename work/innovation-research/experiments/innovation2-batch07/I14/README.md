## Batch07-I14　正交增量融合 Orthogonal Innovation

He 等（2021）[Towards a Unified View of Parameter-Efficient Transfer Learning](https://arxiv.org/pdf/2110.04366)

第五层和第二层共享投影，从当前状态中减去沿浅层方向的投影，只注入正交余量。论文提供适配框架，本地自拟去投影规则。可能删掉需要保留的语义。
首个实测变化在第 5 层。新增参数 33376，验证 NLL 0.422506。两套筛查带改变 9/48 个入槽位置上的文本。NOT_SELECTED。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I14/test.py 或 python -B I14/run.py cuda。所需输入见批次复现命令。
