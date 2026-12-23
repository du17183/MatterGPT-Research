## Batch08-I18　边内端点编号相对距离

Shaw 等（2018）[Self-Attention with Relative Position Representations](https://arxiv.org/pdf/1803.02155)

第四层在连续数字端点处嵌入有向编号差，范围截断至正负七。把相对关系从词位置迁移至图编号，原子序号更换可能破坏表达。
首个实测变化在第 4 层。新增参数 8192，验证 NLL 0.422863。两套筛查带改变 19/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I18/test.py 或 python -B I18/run.py cuda。所需输入见批次复现命令。
