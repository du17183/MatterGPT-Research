## Batch06-I03　首层值残差 First-Value Skip

Zhou 等（2024）[Value Residual Learning](https://arxiv.org/pdf/2410.17897)

第 4、6 层逐通道插值本层和首层 V。改写值而非改输出词。早期位置信息可能过强。
首个实测变化在第 4 层。新增参数 1024，验证 NLL 0.422635。两套筛查带改变 9/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I03/test.py 或 python -B I03/run.py cuda。所需输入见批次复现命令。
