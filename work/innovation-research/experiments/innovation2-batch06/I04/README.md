## Batch06-I04　跨层键值重读 Shallow KV Retrieval

Brandon 等（2024）[Reducing Transformer Key-Value Cache Size with Cross-Layer Attention](https://arxiv.org/pdf/2405.12981)

第六层查询第三层缓存，用头级门融合两次注意力结果。保留原缓存与主通路，未主张压缩显存。多一次注意力。
首个实测变化在第 6 层。新增参数 16，验证 NLL 0.422758。两套筛查带改变 8/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I04/test.py 或 python -B I04/run.py cuda。所需输入见批次复现命令。
