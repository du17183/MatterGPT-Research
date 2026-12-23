## Batch11-I04　软路由与生成分支绑定

Shazeer 等（2017）[Outrageously Large Neural Networks: The Sparsely-Gated Mixture-of-Experts Layer](https://arxiv.org/pdf/1701.06538)

在第 4 层计算六维路由分布，每路只拿对应的分量控制同一个值函数。不是前批浅层四选二专家，分工依赖预定成员身份，未稀疏化计算。
首个实测变化在第 4 层。新增参数 265222，验证 NLL 0.519336。两套筛查带改变 7/48 个入槽位置上的文本。DEV_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I04/test.py 或 python -B I04/run.py cuda。所需输入见批次复现命令。
