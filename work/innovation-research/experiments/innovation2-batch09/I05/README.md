## Batch09-I05　同位置跨头响应归一化

Woo 等（2023）[ConvNeXt V2: Co-designing and Scaling ConvNets with Masked Autoencoders](https://arxiv.org/pdf/2301.00808)

在第五层对一个词的八个头计算响应长度除以头间均值，学习相对响应反馈。将全局响应归一化局限于单词，避免未来信息，幅值不代表重要度。
首个实测变化在第 5 层。新增参数 16，验证 NLL 0.422780。两套筛查带改变 1/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I05/test.py 或 python -B I05/run.py cuda。所需输入见批次复现命令。
