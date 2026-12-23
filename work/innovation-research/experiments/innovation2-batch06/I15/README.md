## Batch06-I15　前驱寻址后继取值 Induction Retrieval

Olsson 等（2022）[In-context Learning and Induction Heads](https://transformer-circuits.pub/2022/in-context-learning-and-induction-heads/index.html)

第五层查询与第四层历史键比较，将检索权重右移一位读取后继值。按隐态相似寻找可用后继，不重排候选。可能强化重复。
首个实测变化在第 5 层。新增参数 16，验证 NLL 0.422832。两套筛查带改变 4/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I15/test.py 或 python -B I15/run.py cuda。所需输入见批次复现命令。
