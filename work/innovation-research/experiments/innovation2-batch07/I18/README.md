## Batch07-I18　无向端点对重数 Pair Multiplicity

Ying 等（2021）[Do Transformers Really Perform Bad for Graph Representation?](https://arxiv.org/pdf/2106.05234)

在已看到第二端点时，以无向对编号计算此前及当前出现次数并查表注入。显式处理多重边，未修改合法集。相同端点可有不同合法平移。
首个实测变化在第 5 层。新增参数 5120，验证 NLL 0.422685。两套筛查带改变 4/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I18/test.py 或 python -B I18/run.py cuda。所需输入见批次复现命令。
