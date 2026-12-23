## Batch08-I14　跨塔特征离散度交换

Huang 与 Belongie（2017）[Arbitrary Style Transfer in Real-time with Adaptive Instance Normalization](https://arxiv.org/pdf/1703.06868)

第五层按八组通道将一塔状态的标准差向另一塔迁移并保留本塔均值。只跨塔传递二阶尺度，无均值替换，可能混淆属性量纲。
首个实测变化在第 5 层。新增参数 16，验证 NLL 0.422874。两套筛查带改变 14/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I14/test.py 或 python -B I14/run.py cuda。所需输入见批次复现命令。
