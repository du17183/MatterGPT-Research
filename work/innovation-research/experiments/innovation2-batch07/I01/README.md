## Batch07-I01　主奇异子空间更新 Query PiSSA

Meng 等（2024）[PiSSA: Principal Singular Values and Singular Vectors Adaptation of Large Language Models](https://arxiv.org/pdf/2404.02948)

第四层双塔查询权重各取前 8 个奇异方向，学习其分解因子并减去初始矩阵，使原始残差冻结。改变内部查询的主奇异方向，区别于词表行搜索。小样本可能扭曲强方向。
首个实测变化在第 4 层。新增参数 16384，验证 NLL 0.421902。两套筛查带改变 14/48 个入槽位置上的文本。NOT_SELECTED。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I01/test.py 或 python -B I01/run.py cuda。所需输入见批次复现命令。
