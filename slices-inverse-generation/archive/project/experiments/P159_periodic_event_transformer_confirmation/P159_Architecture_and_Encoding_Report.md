# 实际模型架构

P153 的 [CodecGPT](../P147_P153_next_generation_algorithm_discovery/src/train_codec153.py#L39) 是宽 192、四层、六头、FFN 768、学习位置表长度 416 的 decoder-only Transformer。输入为两项条件属性与晶系 one-hot 的线性投影，加原始组成固定前缀。推理可生成的展开窗口为 415 个原始 SLICES 词，内部 BOS 为特设输入。普通 BPE 与事件模型各有 1,959,936 个可训练参数，初始种子 153740，主干网络与共享的 512×192 嵌入结构相同。P93 系统基线 B0 来自另一条训练历史，只有形成能输入，带隙作参考评价。

[编解码器](../P147_P153_next_generation_algorithm_discovery/src/codecs153.py#L35) 保持 183 个原始词义。头信息、节点声明以及 EOS 是单词单元。一个已定相位的周期边 (u,v,n) 结合成一个位置。u/v 仍是学习词表上的原始整数端点，n 是原始周期平移词。融合采用三个共享 token embedding 分别转动 0/64/128 维后相加，再加绝对位置与条件。PAD=511、BOS=510，不占用原始词义。

真实概率机制使用 H 表示全局主干一次输出，字段 logits 为共享 embedding 读出：

```text
p(u | H) · p(v | H,u) · p(n | H,u,v)
s1 = H + .75 tanh(roll64(E[u]))
s2 = s1 + .75 tanh(roll128(E[v]))
l1 = E H, l2 = E s1, l3 = E s2
```

训练使用真实上游字段，三项 CE 总和按展开原词数归一。没有全事件词表、pointer head 或额外事件 Transformer。推理逐字段给出冻结 C2 合法集，以当前实际选择条件化后续字段。KV 缓存来自四个主干块的历史 K/V 张量，生成当前事件的内部字段不调用主干。EOS 单独占用词义并在 C2 允许时停止。

```mermaid
flowchart LR
    T[组成与属性提示] --> E[共享嵌入与绝对位置]
    E --> H[四层因果 Transformer 和 KV]
    H --> U[第一字段或单词]
    U --> V[条件式第二字段]
    V --> N[条件式周期镜像词]
    U --> C[冻结 C2 对每个原词更新状态]
    V --> C
    N --> C
    C --> U
    C --> P[周期图与冻结 P96 CIF 重建]
    P --> D[冻结 P0、ALIGNN、E3 与 D4]
```

事件编码与字段头改变预测和缓存单位。C2 决定可接受的转移及原词预算，P96 检验几何与重建，D4 处理验证后的候选集合。

完整支持域验证包括 24,324 条语料、3,501,600 个原词转移、19,440 条含同原子对多重周期边、1,732 条含自镜像边和边界反例。对额外改编号、反向和换序实例，周期图等价与无损展开同时核实。见 [逐例清单](P159A_architecture_and_encoding/P159A_Roundtrip_Results.csv) 和 [事件规范](P159A_architecture_and_encoding/P159A_Event_Encoding_Specification.md)。
