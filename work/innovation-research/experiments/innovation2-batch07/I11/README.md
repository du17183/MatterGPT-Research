## Batch07-I11　条件塔交叉寻址 Reciprocal Cross-Attention

Vaswani 等（2017）[Attention Is All You Need](https://arxiv.org/pdf/1706.03762)

第五层每个塔用本塔查询读另一塔的因果键值并学习通道混合。寻址整个可见历史，区别于逐位置交叉缝合。可能稀释自注意力。
首个实测变化在第 5 层。新增参数 1024，验证 NLL 0.422599。两套筛查带改变 6/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I11/test.py 或 python -B I11/run.py cuda。所需输入见批次复现命令。
