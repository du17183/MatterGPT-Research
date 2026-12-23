# C2 的生成状态与闭合预算

对词表 $V$，前缀状态为 $s=(p,h,n,C,u,v,E)$，其中 $p$ 取 header、atoms、second、image、edge、ended 或 unknown，$h$ 为已读晶系头，$n$ 为声明原子数，$C\subseteq\{0,\ldots,n-1\}$ 为已被完整边覆盖的节点，$u,v$ 是未写完边的引用。$E$ 存三元组 $(u,v,t)$ 的方向规范化键，用于重复计数和审计。冻结词表大小为 183，可寻址编号为 0–19。周期平移词 $t$ 由三个符号组成，符号来自 $\{-,o,+\}$。已声明端点的候选集合是连续索引的前 $n$ 项。

设 $r$ 为含当前决策的剩余 token 数，$m=n-|C|$，$B(m)=3\lceil\max(m,0)/2\rceil$。因为一条边最多新增两个覆盖节点，剩余完整边至少 $\lceil m/2\rceil$ 条。自边对 $\{u,v\}$ 去重。该计数为必要的预算下界。以下扣减对应固定源码，并未额外留出最终 EOS。

| 状态与候选 | 允许条件 | 更新 |
| --- | --- | --- |
| header 中读下一头 token | $r\ge 5+\mathrm{distance}(h+w)$ | $h\gets h+w$ |
| 合法头后启动元素 | $r\ge 4$ | $n=1$，atoms |
| atoms 中再声明元素 | $n<20,\ r\ge1+B(m+1)$ | $n$ 加一 |
| atoms/edge 中首端点 $i$ | $0\le i<n$ 且 $r\ge 3+B(m-\mathbf{1}_{i\notin C}-1)$ | $u=i$，second |
| second 中第二端点 $i$ | $0\le i<n$ 且 $r\ge 2+B(m-\lvert\{u,i\}\setminus C\rvert)$ | $v=i$，image |
| image 中周期标签 | $r\ge 1+B(m-\lvert\{u,v\}\setminus C\rvert)$ | $C\gets C\cup\{u,v\}$，记边，edge |
| edge 中 EOS | $m=0$ | ended |
| unknown 或合法集合为空 | 记录失败 | 发送 EOS 占位用于停止，端点不计成功 |

    构造词表索引和晶系头前缀，初始化状态
    每个请求从冻结模型输出的 logits 开始
      取合法集合 A(s, r)，将其补集的 logits 设为负无穷
      在 A 上应用固定温度、top-k 和 top-p，再用配对流采样
      记录 token 和状态转移，完整边结束后更新覆盖
      自然 EOS 时保存真实序列，空支持或达到上限时记录失败
    重构和检查 CIF，所有失败留在请求分母

C3 在同一语法上增加原生图终止检查，包括冻结的重复边处理和原生周期图合法性。C2 允许的自然终止保证词法与端点引用合法、已声明节点均被覆盖。连通性、周期秩、晶胞可实现性与物理质量由下游单独检查。P115/P116 在写完已知组成提示后进入 second，约束主要作用于边生成。节点上限在 P16 自由组成实验中的贡献应单独报告。

[状态转移 constraints.py](../../p15_20261122/src/constraints.py#L72) · [缓存阈值源码](../P30_constrained_curriculum/src/mask30.py#L32) · [实际掩码与采样](../P108_b2_grouped_prefix_drift/inference/scheduler_interface.py#L193)。
