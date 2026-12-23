## Batch06-I20　端点定向消息 Incident Message Memory

Gilmer 等（2017）[Neural Message Passing for Quantum Chemistry](https://arxiv.org/pdf/1704.01212)

第五层遇到端点时汇总此前已完成的入射边，以入出方向和差积累平移和计数，映射回隐藏状态。无需真实图或额外重构。按前缀聚合，非原论文的整图传播。
首个实测变化在第 5 层。新增参数 8848，验证 NLL 0.422659。两套筛查带改变 5/48 个入槽位置上的文本。DIAGNOSTIC_ONLY。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I20/test.py 或 python -B I20/run.py cuda。所需输入见批次复现命令。
