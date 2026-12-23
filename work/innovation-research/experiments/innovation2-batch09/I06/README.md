## Batch09-I06　双头联合地址通路

Bhojanapalli 等（2020）[Low-Rank Bottleneck in Multi-head Attention Models](https://arxiv.org/pdf/2002.07028)

以额外的一条 128 维查询对第六层两个头拼接后的历史键同时寻址，聚合其值并回写。测试单头打分维度瓶颈，不使用新缓存，但增加一次注意力。
首个实测变化在第 6 层。新增参数 131072，验证 NLL 0.422730。两套筛查带改变 2/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I06/test.py 或 python -B I06/run.py cuda。所需输入见批次复现命令。
