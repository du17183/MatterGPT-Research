## Batch11-I03　反向配对的隐变量

van den Oord 等（2016）[Conditional Image Generation with PixelCNN Decoders](https://arxiv.org/pdf/1606.05328)

第三层以三个向量及对应反向量构成六种生成全程共享的隐变量。原文参考条件自回归思想，反向配对由本地设计。层内扰动和为零不代表概率不变。
首个实测变化在第 3 层。新增参数 1536，验证 NLL 0.519913。两套筛查带改变 15/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I03/test.py 或 python -B I03/run.py cuda。所需输入见批次复现命令。
