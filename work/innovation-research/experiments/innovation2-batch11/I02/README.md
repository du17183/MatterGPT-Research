## Batch11-I02　批内秩一权值集成

Wen 等（2020）[BatchEnsemble: An Alternative Approach to Efficient Ensemble and Lifelong Learning](https://arxiv.org/pdf/2002.06715)

在第 4 层对每路 V 的投影输入、输出设置专属因子，隐式形成六个共享权重的成员。六个成员各负责一个提议，不额外采样也不平均词分布。
首个实测变化在第 4 层。新增参数 6144，验证 NLL 0.519850。两套筛查带改变 4/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I02/test.py 或 python -B I02/run.py cuda。所需输入见批次复现命令。
