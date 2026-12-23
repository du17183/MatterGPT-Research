## Batch06-I02　守恒双流传输 Conservative Two-Stream

Xie 等（2025）[mHC: Manifold-Constrained Hyper-Connections](https://arxiv.org/pdf/2512.24880)

第三至五层在主流和辅助流间按二阶双随机矩阵搬运状态差，另学残差写入。只保留双流闭式约束，未使用完整 mHC。与通道双随机注意力作用轴不同。
首个实测变化在第 4 层。新增参数 6，验证 NLL 0.422784。两套筛查带改变 7/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I02/test.py 或 python -B I02/run.py cuda。所需输入见批次复现命令。
