## Batch06-I19　闭边三元绑定 Edge Binding

Kim 等（2016）[Hadamard Product for Low-Rank Bilinear Pooling](https://arxiv.org/pdf/1610.04325)

第四层仅在读到平移词时将前两端点值和三轴平移投影后逐维相乘，写入注意力输出。绑定已完成边，不修改任何候选。低秩交互可能丢信息。
首个实测变化在第 4 层。新增参数 49344，验证 NLL 0.422793。两套筛查带改变 2/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I19/test.py 或 python -B I19/run.py cuda。所需输入见批次复现命令。
