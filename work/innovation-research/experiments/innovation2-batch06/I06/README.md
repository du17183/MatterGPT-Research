## Batch06-I06　双向条件调制 Reciprocal FiLM

Perez 等（2017）[FiLM: Visual Reasoning with a General Conditioning Layer](https://arxiv.org/pdf/1709.07871)

第五层的另一分支产生本分支逐词缩放和偏移，双向同时更新。依赖输入内容的非线性仿射调制，弱条件可能导致偏置。
首个实测变化在第 5 层。新增参数 25616，验证 NLL 0.422691。两套筛查带改变 8/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I06/test.py 或 python -B I06/run.py cuda。所需输入见批次复现命令。
