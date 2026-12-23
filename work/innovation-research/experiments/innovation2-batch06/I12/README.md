## Batch06-I12　动态边窗卷积 Dynamic Edge Window

Wu 等（2019）[Pay Less Attention with Lightweight and Dynamic Convolutions](https://arxiv.org/pdf/1901.10430)

第四层按当前状态为每头预测 4 个非负权重，聚合最近四个值。因果核覆盖一个三元组及相邻词。短窗边界可能错位。
首个实测变化在第 4 层。新增参数 16416，验证 NLL 0.423027。两套筛查带改变 16/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I12/test.py 或 python -B I12/run.py cuda。所需输入见批次复现命令。
