# 20 个方向的文献、源码与新颖性审计

检索日期为北京时间 2026-12-07。每项有三项直接相关的论文或作者实现，并用相关方法段与本地代码定位比较。公开方法包括未安装的运行时和需另行训练的模型；具体实跑基线以实验输出为准。论文里的性能数字均未带入 MatterGPT。PolyGraph §3 已明确最大 grid、常驻 device plan 及活跃大小守卫，因此 J09 直接降为工程复现。J14 可作为 SIMD 特化实现对照，但通用向量化先例与 P173/P290 已有准确状态规则持续限制原创性。


## J01 合法排名稳定性 Early Exit

在一条并行分支截断处比较合法支持 top1 margin 与全词表 margin；全深度为真值。历史重叠为 P106 原组件学习；P268 I06 仅按状态切换采样无层门。主要风险为每分支一层，缺串行中间读出，分支消融可能失准。

- Confident Adaptive Language Modeling。在中间层读出，以置信度校准序列质量并处理缺层历史缓存。[原文](https://papers.neurips.cc/paper_files/paper/2022/file/6fac9e316a4ae75ea244ddcef1982c71-Paper-Conference.pdf) · [源码或方法入口](https://github.com/google-research/t5x/tree/main/t5x/contrib/calm)。
- LayerSkip。层退出训练后用共享模型深层验证早退草稿。[原文](https://aclanthology.org/2024.acl-long.681/) · [源码或方法入口](https://github.com/facebookresearch/LayerSkip)。
- SkipDecode。单调层数策略控制批处理与前序 KV 可见性。[原文](https://arxiv.org/abs/2307.02628) · [源码或方法入口](https://arxiv.org/pdf/2307.02628)。

## J02 合法 Logit 排序保持混合精度

以每个合法 logit 的绝对误差上界，第一名下界大于所有其余上界才放行，其他走高精度。历史重叠为 P51/P52 数值修复仅针对 TOP；P290 N12 未执行预提案。主要风险为获取逐项误差界可能比直接 dense 更贵。

- SmoothQuant。离线缩放迁移激活难度后做 W8A8。[原文](https://arxiv.org/abs/2211.10438) · [源码或方法入口](https://github.com/mit-han-lab/smoothquant)。
- LLM.int8()。保留离群子空间高精度与剩余 INT8。[原文](https://arxiv.org/abs/2208.07339) · [源码或方法入口](https://github.com/bitsandbytes-foundation/bitsandbytes)。
- FP8 Formats for Deep Learning。E4M3/E5M2 与缩放，数值保真约束与硬件格式分开。[原文](https://arxiv.org/abs/2209.05433) · [源码或方法入口](https://github.com/NVIDIA/TransformerEngine)。

## J03 约束敏感 KV 量化

按关键端点相位延长高精度尾，压缩旧 K/V，比较 KL。历史重叠为 P107 SlotKV；P290 I12 调度非精度。主要风险为缓存体量偏低，真正 bit packing 尚缺。

- KIVI。K 按通道、V 按 Token 非对称量化，短尾保精度。[原文](https://openreview.net/pdf?id=L057s2Rq8O) · [源码或方法入口](https://github.com/jy-yuan/KIVI)。
- KVTuner。对每层 K/V 进行离线多目标精度搜索。[原文](https://arxiv.org/html/2502.04420v2#S5) · [源码或方法入口](https://arxiv.org/html/2502.04420v2#S6)。
- KVmix。层梯度敏感性与关键 Token 动态保留、CUDA 低比特存取。[原文](https://arxiv.org/html/2506.08018v1#S3) · [源码或方法入口](https://arxiv.org/html/2506.08018v1#S3.SS4)。

## J04 约束敏感 KV 保留

等保持数量，选择 K 范数加端点权重并重算精确最后查询。历史重叠为 P290 N06 待测预提案；无淘汰方法冻结。主要风险为失去结构上下文导致支持内分布失真。

- Ada-KV。淘汰带来的注意力输出损失界，头间分配预算。[原文](https://proceedings.neurips.cc/paper_files/paper/2025/file/a40ff56daab9f4808b1e18350c8a11ce-Paper-Conference.pdf) · [源码或方法入口](https://github.com/FFY0/AdaKV)。
- H2O Heavy-Hitter Oracle。累积注意力与最近 Token 联合保留。[原文](https://arxiv.org/abs/2306.14048) · [源码或方法入口](https://github.com/FMInference/H2O)。
- AsymCache。多段 KV 与位置相关重算代价驱逐。[原文](https://arxiv.org/abs/2606.02964) · [源码或方法入口](https://arxiv.org/pdf/2606.02964)。

## J05 C2 验证 Jacobi Block

对提议块逐位置重建合法集，直到首个分歧，证明 Greedy 已接受前缀。历史重叠为 P33 投机与 P46 K2 多头训练；P270 仅末尾概率。主要风险为没有因果并行训练提议，可能越验证越慢。

- Jacobi Forcing。渐进蒸馏训练因果并行提议模型。[原文](https://proceedings.mlr.press/v306/hu26aa.html) · [源码或方法入口](https://github.com/hao-ai-lab/JacobiForcing)。
- Lookahead Decoding。Jacobi 轨迹提 n-gram 提议及精确验证。[原文](https://arxiv.org/abs/2402.02057) · [源码或方法入口](https://github.com/hao-ai-lab/LookaheadDecoding)。
- Speculative Decoding。提议与目标概率比校正，完整采样等价需要残差取样。[原文](https://proceedings.mlr.press/v202/leviathan23a/leviathan23a.pdf) · [源码或方法入口](https://github.com/huggingface/transformers)。

## J06 融合式 C2 Mask–TopK–Sampling

在完整 Dense head 后预序对 mask、温度、TopK、TopP、inverse-CDF，p=1 无排序。历史重叠为 P290 I07 只改 head，I09 mask 传输。主要风险为小词表的核差占总时间小，现有融合可复现。

- FlashInfer。预规划 ragged/paged attention 与 GPU 采样。[原文](https://arxiv.org/abs/2501.01005) · [源码或方法入口](https://docs.flashinfer.ai/api/attention.html)。
- Triton fused softmax。单 tile reduction，避免多 kernel 与重复读写。[原文](https://triton-lang.org/main/getting-started/tutorials/02-fused-softmax.html) · [源码或方法入口](https://github.com/triton-lang/triton)。
- FlashInfer exact Top-K。radix/filter 和 deterministic tie，复用来判断强比较要求。[原文](https://github.com/flashinfer-ai/flashinfer/blob/main/flashinfer/topk.py) · [源码或方法入口](https://github.com/flashinfer-ai/flashinfer/blob/main/include/flashinfer/topk.cuh)。

## J07 带上界证书的合法精确 Top-K

分块上界按字典序与 kth 保留者比较，要认证还需全块 max。历史重叠为 P290 I07 先稀疏输出，不做筛选认证。主要风险为上界扫描已读取整个合法集合。

- RadiK。分布自适应 radix 并选择确切 k 项。[原文](https://doi.org/10.1145/3650200.3656596) · [源码或方法入口](https://github.com/leefige/radik)。
- FlashInfer exact Top-K。radix/filter 和 deterministic tie，复用来判断强比较要求。[原文](https://github.com/flashinfer-ai/flashinfer/blob/main/flashinfer/topk.py) · [源码或方法入口](https://github.com/flashinfer-ai/flashinfer/blob/main/include/flashinfer/topk.cuh)。
- FlashInfer。预规划 ragged/paged attention 与 GPU 采样。[原文](https://arxiv.org/abs/2501.01005) · [源码或方法入口](https://docs.flashinfer.ai/api/attention.html)。

## J08 GPU 常驻确定性约束采样

Philox(request_key,position) 和逆 CDF 协议，卡上计数与 CPU逐字验证。历史重叠为 P290 N02 未执行提案，P107 请求 seed。主要风险为随机数确定无法保证 batch 数值等同。

- Random123。请求键和计数器生成 Philox，可与执行顺序无关。[原文](https://users.cs.utah.edu/~hari/teaching/bigdata/random123sc11.pdf) · [源码或方法入口](https://github.com/DEShawResearch/random123)。
- vLLM Reproducibility。明确区分随机数、调度及硬件数值的可复现范围。[原文](https://docs.vllm.ai/en/stable/usage/reproducibility/) · [源码或方法入口](https://github.com/vllm-project/vllm)。
- FlashInfer。预规划 ragged/paged attention 与 GPU 采样。[原文](https://arxiv.org/abs/2501.01005) · [源码或方法入口](https://docs.flashinfer.ai/api/attention.html)。

## J09 动态 CUDA Graph Plan Buffer

固定指针最大 grid，设备侧 plan[active,slot] 守卫。历史重叠为 P107 active row；P290 I12 旧调度性能。主要风险为核心机制与 PolyGraph 相同。

- PolyGraph。最大固定 grid 与 device plan buffer，逐次写活跃维度/slot。[原文](https://arxiv.org/html/2610.23861v1#S3) · [源码或方法入口](https://arxiv.org/html/2610.23861v1#S3.SS2)。
- Hybrid JIT–CUDA Graph。联合按形状捕获和 profile，限定动态回退。[原文](https://guangzhou.cs.uwm.edu/publication/compsac2026_CudaGraph.pdf) · [源码或方法入口](https://arxiv.org/abs/2604.23467)。
- NVIDIA CUDA Graphs。固定捕获与节点参数更新边界。[原文](https://docs.nvidia.com/cuda/cuda-programming-guide/04-special-topics/cuda-graphs.html) · [源码或方法入口](https://docs.nvidia.com/cuda/cuda-runtime-api/cuda_runtime_api/group__CUDART__GRAPH.html)。

## J10 Ragged Attention 与 C2 Sidecar

将每行精确 seg offset 绑定 C2，测试分组无 pad 聚合，相同注意力定义。历史重叠为 P107 SlotKV 混龄 padding；P280 真实调度回放。主要风险为框架逐行 launch 抵消去 padding。

- FlashInfer。预规划 ragged/paged attention 与 GPU 采样。[原文](https://arxiv.org/abs/2501.01005) · [源码或方法入口](https://docs.flashinfer.ai/api/attention.html)。
- PagedAttention。分页、多请求分支复用及 copy-on-write。[原文](https://arxiv.org/abs/2309.06180) · [源码或方法入口](https://github.com/vllm-project/vllm)。
- FlashAttention-2。共享显存分块与变长 attention API。[原文](https://arxiv.org/abs/2307.08691) · [源码或方法入口](https://github.com/Dao-AILab/flash-attention)。

## J11 Copy-on-Write Branch KV

同条件且 token 前缀逐字一致才复用页，分叉复制最后不完整页。历史重叠为 P216 AR-Fixed-K2 搜索，P107 KV，历史 N20 状态。主要风险为共享前缀短，页内浪费大于复用。

- Efficient Beam Search Using Trie-Based Decoding。每共享前缀单一 KV 与跨分支并行。[原文](https://arxiv.org/abs/2502.00085) · [源码或方法入口](https://aclanthology.org/2025.emnlp-main.748/)。
- PagedAttention。分页、多请求分支复用及 copy-on-write。[原文](https://arxiv.org/abs/2309.06180) · [源码或方法入口](https://github.com/vllm-project/vllm)。
- SGLang RadixAttention。树形前缀缓存与请求调度。[原文](https://arxiv.org/abs/2312.07104) · [源码或方法入口](https://github.com/sgl-project/sglang)。

## J12 精确中断与恢复

阶段锚点完整 C2 checkpoint 加尾部重放和计数 RNG，KV 仅容量走查。历史重叠为 P290 N01 未执行；不等同 I04 生成修复。主要风险为未证跨 GPU，真实恢复难度高于状态恢复。

- Llumnix。解码请求与缓存活迁移，可跨实例负载均衡。[原文](https://arxiv.org/abs/2406.03243) · [源码或方法入口](https://github.com/AlibabaPAI/llumnix)。
- InferCept。中断请求的缓存保持、丢弃与资源贸易。[原文](https://arxiv.org/pdf/2402.01869) · [源码或方法入口](https://arxiv.org/abs/2402.01869)。
- CacheGen。KV 流式传送及缓存压缩。[原文](https://arxiv.org/abs/2310.07240) · [源码或方法入口](https://github.com/UChi-JCL/CacheGen)。

## J13 确定性 Replay

逐步 Token、计数器及 mask 哈希，摘要链发现首个边界。历史重叠为 P289 I18 搜索错误，本项只复放和定位。主要风险为未验证真实 CPU/GPU 模型差异上的新增价值。

- rr Lightweight User-Space Record & Replay。以外部非确定事件作重放日志而非所有内部状态。[原文](https://arxiv.org/abs/1705.05937) · [源码或方法入口](https://github.com/rr-debugger/rr)。
- vLLM Reproducibility。明确区分随机数、调度及硬件数值的可复现范围。[原文](https://docs.vllm.ai/en/stable/usage/reproducibility/) · [源码或方法入口](https://github.com/vllm-project/vllm)。
- Random123。请求键和计数器生成 Philox，可与执行顺序无关。[原文](https://users.cs.utah.edu/~hari/teaching/bigdata/random123sc11.pdf) · [源码或方法入口](https://github.com/DEShawResearch/random123)。

## J14 SIMD CPU Parser

并行 8 端点覆盖下界，按合法位批处理 set bit，原生状态仍保留。历史重叠为 P290 I08 是 CUDA 状态、I14 是状态复用。主要风险为桥接和 native terminal 不在算子增量内。

- simdjson。向量化 Token 分类后串行结构解析。[原文](https://arxiv.org/abs/1902.08318) · [源码或方法入口](https://github.com/simdjson/simdjson)。
- XGrammar。分离上下文无关支持集与运行时 grammar 检查。[原文](https://arxiv.org/abs/2411.15100) · [源码或方法入口](https://github.com/mlc-ai/xgrammar)。
- Gram2Token。token 级约束自动机与 GPU 执行，区别周期覆盖位图。[原文](https://proceedings.mlr.press/v306/hua26b.html) · [源码或方法入口](https://proceedings.mlr.press/v306/hua26b.html)。

## J15 周期图状态 JIT 特化

把相位写入模板，加载时按 selector 派发，探测去分支上界。历史重叠为 P173 F04 编译 cutoff、P290 I14 投影。主要风险为模板分发无增益，动态 JIT 编译更贵。

- LLVM ORC JIT。延迟编译和符号链接，编译成本计入。[原文](https://llvm.org/docs/ORCv2.html) · [源码或方法入口](https://github.com/llvm/llvm-project)。
- Gram2Token。token 级约束自动机与 GPU 执行，区别周期覆盖位图。[原文](https://proceedings.mlr.press/v306/hua26b.html) · [源码或方法入口](https://proceedings.mlr.press/v306/hua26b.html)。
- XGrammar。分离上下文无关支持集与运行时 grammar 检查。[原文](https://arxiv.org/abs/2411.15100) · [源码或方法入口](https://github.com/mlc-ai/xgrammar)。

## J16 增量 SLICES-to-CIF

每完成一边更新规范端点与平移标号，多重边留存；独立段解析复核。历史重叠为 P96 full rebuild；P123 多重边与 P124 规约。主要风险为精确合法图不保证连续几何局部可更新。

- SLICES inverse representation。边标号图经嵌入、力场和几何优化得到三维晶体。[原文](https://www.nature.com/articles/s41467-023-42870-7) · [源码或方法入口](https://github.com/xiaohang007/SLICES)。
- DBToaster。对增量依赖重复求差分维护视图。[原文](https://dbtoaster.github.io/papers/pvldb2012-dbtoaster.pdf) · [源码或方法入口](https://github.com/dbtoaster/dbtoaster-backend)。
- Differential Dataflow。对增量输入保持计算结果与历史版本。[原文](https://www.microsoft.com/en-us/research/publication/differential-dataflow/) · [源码或方法入口](https://github.com/TimelyDataflow/differential-dataflow)。

## J17 Work-Stealing CIF 重建

每 worker 一队列，本地空则窃队末，所有服务不删。历史重叠为 P173 T01 流水开销，P290 I15 单队列。主要风险为短任务同盘，普通 FIFO 已接近同等效果。

- Scheduling Multithreaded Computations by Work Stealing。本地 deque 空时从随机受害者偷取任务，分析 work/span。[原文](https://doi.org/10.1145/324133.324234) · [源码或方法入口](https://static.usenix.org/publications/library/proceedings/ana97/full_papers/blumofe/blumofe_html/node2.html)。
- Dask scheduler work stealing。计算/通信成本感知的跨 worker 任务迁移。[原文](https://distributed.dask.org/en/stable/work-stealing.html) · [源码或方法入口](https://github.com/dask/distributed)。
- Ray。控制/数据面任务和实际资源调度。[原文](https://www.usenix.org/conference/osdi18/presentation/moritz) · [源码或方法入口](https://github.com/ray-project/ray)。

## J18 GPU 周期几何验证

用 ||L⁻¹||_F 给全格点枚举有限球界，解析斜晶胞加护栏。历史重叠为 P96 geometry_constraints 不同尺寸护栏。主要风险为成本随斜率迅速放大，单 pair 不能外推整图。

- Atomic Simulation Environment。Minkowski 规约处理一般周期最小像，截断邻居条件。[原文](https://wiki.fysik.dtu.dk/ase/ase/geometry.html) · [源码或方法入口](https://gitlab.com/ase/ase/-/blob/master/ase/geometry/geometry.py)。
- pymatgen。独立的晶格最短周期像实现。[原文](https://pymatgen.org/pymatgen.core.html#pymatgen.core.lattice.Lattice.get_distance_and_image) · [源码或方法入口](https://github.com/materialsproject/pymatgen)。
- Babai nearest plane。近似最近格点与 exact enumeration 区分。[原文](https://doi.org/10.1007/BF02579403) · [源码或方法入口](https://en.wikipedia.org/wiki/Lattice_problem)。

## J19 残差证书混合精度几何求解

FP32 解后用残差乘精确保守逆范数上界，不满足则回退 FP64。历史重叠为 P96 matrix_solver，P6/P7 优化器成本。主要风险为求逆证书成本超过小系统主解。

- Three-precision iterative refinement。低精度分解后用高精度残差与精化。[原文](https://epubs.siam.org/doi/10.1137/17M1140819) · [源码或方法入口](https://epubs.siam.org/doi/10.1137/17M1140819)。
- LAPACK DSGESV。混精改进和必要时回退全精度。[原文](https://www.netlib.org/lapack/explore-html/d8/dc6/group__gesv__mixed_ga2dd852850de165b9150bb7ee4f4ca3e9.html) · [源码或方法入口](https://github.com/Reference-LAPACK/lapack)。
- Tensor Core mixed precision refinement。计入分解、残差、可收敛条件与设备加速。[原文](https://doi.org/10.1098/rspa.2020.0110) · [源码或方法入口](https://doi.org/10.1098/rspa.2020.0110)。

## J20 跨阶段 Backpressure

有界未完成重建队列阻塞生产者，保留全部请求。历史重叠为 P173 T01，P290 I15 不含跨阶段多池。主要风险为实机评价/重建重叠和内存未完整计时。

- DistServe。分离 prefill/decode 的 SLO 与 goodput 评价。[原文](https://www.usenix.org/conference/osdi24/presentation/zhong-yinmin) · [源码或方法入口](https://github.com/LLMServe/DistServe)。
- Stability properties of constrained queueing systems。以队列差和可行服务矩阵建立吞吐最优策略。[原文](https://doi.org/10.1109/9.182479) · [源码或方法入口](https://doi.org/10.1109/9.182479)。
- Reactive Streams。有界消费者需求累计，建立非阻塞背压。[原文](https://www.reactive-streams.org/) · [源码或方法入口](https://github.com/reactive-streams/reactive-streams-jvm)。
