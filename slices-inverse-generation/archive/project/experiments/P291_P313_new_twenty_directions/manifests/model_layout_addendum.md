# 原生拓扑核对补记（首次生成 logits 之前）

P195 配置 n_layer=1，但正文模型两个并行的属性和晶系分支各有一个 Block，并在融合后输出。每个分支没有非零串行中间深度。J01 可固定跳过晶系分支的唯一 Block，保留该分支的原条件输入作近似，再以合法支持 margin 对照全词表 margin。此项归为分支消融诊断，常规 CALM/LayerSkip 在同一冻结主干不能忠实开展。首次 hook 名为 blocks，未取得任何 hidden 或结果便 AttributeError，失败归档。
