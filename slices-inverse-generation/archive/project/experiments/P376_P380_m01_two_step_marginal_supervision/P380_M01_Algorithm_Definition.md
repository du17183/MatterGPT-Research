# C2 状态驱动的两步边缘监督

定义原词前缀 \(x_{\le t}\)、原 C2 状态 \(s_t\)、剩余预算 \(b_t\) 和来自原生掩码的合法集合 \(A(s_t,b_t)\)。冻结 Teacher 的主预测 logits 经过合法集温度 1 softmax 得到 \(p_T(v\mid x_{\le t},s_t,b_t)\)。对每个 \(v\in A\)，复制并用原 \(T\) 推进状态，下一约束使用 \(b_t-1\) 和拼接 v 的完整模型前缀。停止支为吸收 EOS，跳过真实模型的下一前向。当前仅在还存在真实第二词的位置定义 Gold 结果。

\[
q_2(u\mid x_{\le t},s_t,b_t)=\sum_{v\in A(s_t,b_t)}
p_T(v\mid x_{\le t},s_t,b_t)\,p_T(u\mid x_{\le t}v,T(s_t,v),b_t-1).
\]

\(A_2\) 是全部分支次步合法集合的并集。所有合法分支下一步有单位质量，故 \(q_2\) 归一。如果选择集合第一步质量 \(M\)，令 \(\hat q\) 为保留部分除以 \(M\)，可得 \(q_2=M\hat q+(1-M)q_{tail}\)，于是 \(\operatorname{TV}(q_2,\hat q) \le 1-M\)。在支持集合随分支变化的状态，正向 KL 仍可为无穷。这一点不能用 TV 的保证覆盖。

训练损失为原 H1 CE 加 \(\lambda\operatorname{KL}(q_2\|p^{(2)}_S|_{A_2})\)。所有分支由冻结 Teacher，输出 detach。Student H2 沿 P46 同一拓扑和初始化。B2 在真实第一词之后用原 C2 掩码归一 H2，并用真实第二词 CE。部署仍使用 H1 及原 C0/C2。P376/P377 的 q 采用局部温度 1、未截断词表 softmax，生产采样的 temperature、top-k 和 top-p 没有纳入本概率定义，也没有改动生产采样。

[冻结协议](manifests/prereg.md) · [原生 C2 路径、Teacher 与词表身份](manifests/execution_lock.json) · [精确实现](src/probability_audit.py)
