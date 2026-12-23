## Batch07-I16　相邻位移转角 Adjacent Translation Turns

Gilmer 等（2017）[Neural Message Passing for Quantum Chemistry](https://arxiv.org/pdf/1704.01212)

相邻两条已完成边的平移向量取叉积、点积和模长平方，在第二个平移词后注回。本地自拟关系特征，序列相邻不保证空间相邻，非三维实际键角。
首个实测变化在第 5 层。新增参数 12968，验证 NLL 0.422744。两套筛查带改变 0/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I16/test.py 或 python -B I16/run.py cuda。所需输入见批次复现命令。
