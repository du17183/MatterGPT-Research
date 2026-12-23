## Batch06-I17　同端点重访间隔 Endpoint Return Time

Shaw 等（2018）[Self-Attention with Relative Position Representations](https://arxiv.org/pdf/1803.02155)

第四层只对已出现的同编号端点计算距上次出现的词步数，在 17 截断并嵌入。关系条件相对距离，不预测端点指针。未出现与极远共桶。
首个实测变化在第 4 层。新增参数 9216，验证 NLL 0.422812。两套筛查带改变 4/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I17/test.py 或 python -B I17/run.py cuda。所需输入见批次复现命令。
