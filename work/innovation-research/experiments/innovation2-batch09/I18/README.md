## Batch09-I18　元素同类连接密度

Hamilton 等（2017）[Inductive Representation Learning on Large Graphs](https://arxiv.org/pdf/1706.02216)

由两端编号回读原子声明，计算已完成边中同元素边比例并写回区间嵌入。借鉴节点属性聚合。比单点元素读取多一层关系统计，单元素体系退化。
首个实测变化在第 4 层。新增参数 2560，验证 NLL 0.422793。两套筛查带改变 8/48 个入槽位置上的文本。DIAGNOSTIC_ONLY。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I18/test.py 或 python -B I18/run.py cuda。所需输入见批次复现命令。
