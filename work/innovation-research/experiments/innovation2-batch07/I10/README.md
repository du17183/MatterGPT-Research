## Batch07-I10　跨序列事件预测 Event CPC

van den Oord 等（2018）[Representation Learning with Contrastive Predictive Coding](https://arxiv.org/pdf/1807.03748)

用第四层状态区分三步之后同一序列和其他序列的第七层状态，构造时间对比损失。跨样本事件归属判别，区别于未来隐态回归或同相位词对比，推理不用未来状态。
首个实测变化在第 4 层。新增参数 24600，验证 NLL 0.422567。两套筛查带改变 3/48 个入槽位置上的文本。NOT_SELECTED。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I10/test.py 或 python -B I10/run.py cuda。所需输入见批次复现命令。
