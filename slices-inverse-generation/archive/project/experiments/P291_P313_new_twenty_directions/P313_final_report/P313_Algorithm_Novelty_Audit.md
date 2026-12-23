# 本地重叠及独立贡献条件

| 编号 | 新增机制 | 历史路径 | 强对照 | 裁决依据 |
| --- | --- | --- | --- | --- |
| J01 | 在一条并行分支截断处比较合法支持 top1 margin 与全词表 margin；全深度为真值 | P106 原组件学习；P268 I06 仅按状态切换采样无层门 | 固定深度、全深度、CALM 与 LayerSkip 资产核查 | 两个并行分支各一层，CALM/LayerSkip 需要的中间深度缺失。未证明按合法排名可安全跳过分支。 |
| J02 | 以每个合法 logit 的绝对误差上界，第一名下界大于所有其余上界才放行，其他走高精度 | P51/P52 数值修复仅针对 TOP；P290 N12 未执行预提案 | FP32 FP16 BF16 FP8，INT8 operand，直接低精度 GPU GEMM | 上界可行，但逐项界要额外 matmul 或离线校准。H20 静态 FP16/BF16/FP8 head 已测，动态执行、INT8 真 kernel 与真实端点未证。 |
| J03 | 按关键端点相位延长高精度尾，压缩旧 K/V，比较 KL | P107 SlotKV；P290 I12 调度非精度 | FP16、INT8、KIVI 类非对称诊断；KVTuner KVmix 文献非实跑 | 数值回放仅量化重编码。未观测到此短窗系统的实际显存瓶颈，停止扩量。 |
| J04 | 等保持数量，选择 K 范数加端点权重并重算精确最后查询 | P290 N06 待测预提案；无淘汰方法冻结 | 全 KV、recent、范数；Ada-KV AsymCache 仅源码边界 | 结构启发没有超过范数保留，且与完整 KV 的真实预测差大。 |
| J05 | 对提议块逐位置重建合法集，直到首个分歧，证明 Greedy 已接受前缀 | P33 投机与 P46 K2 多头训练；P270 仅末尾概率 | 普通 AR、无训练 Jacobi 点，公开 Jacobi Forcing 无同任务权重 | 只有冻结权重的 block 诊断；未越过普通 AR，未移植训练型 Jacobi Forcing。 |
| J06 | 在完整 Dense head 后预序对 mask、温度、TopK、TopP、inverse-CDF，p=1 无排序 | P290 I07 只改 head，I09 mask 传输 | 同序 FP64 CDF、无排序 Torch/Triton、原生 Multinomial | 可保留实现。算子之外无 10% 端到端收益，融合方法已有前驱。加对等 Triton 后 CUDA 增量 14.57% [14.06%, 15.07%]。 |
| J07 | 分块上界按字典序与 kth 保留者比较，要认证还需全块 max | P290 I07 先稀疏输出，不做筛选认证 | 稳定排序、torch.topk 与 radix 公开实现 | 在 dense 固定输出上添加读入，没有相对 Radix 或 torch.topk 的强新杠杆。GPU 只计公开对照。 |
| J08 | Philox(request_key,position) 和逆 CDF 协议，卡上计数与 CPU逐字验证 | P290 N02 未执行提案，P107 请求 seed | 原生 CPU/GPU、已公开批不变模式 | 现成计数器可复用；旧 sampler、整个模型与完整 native 周期状态未统一作为独立常驻系统。 |
| J09 | 固定指针最大 grid，设备侧 plan[active,slot] 守卫 | P107 active row；P290 I12 旧调度性能 | 同一 kernel eager、固定图与已公开 PolyGraph | 动态 Plan Buffer 与 PolyGraph 核心同构。可用工程复现，无法申报独立算法。 |
| J10 | 将每行精确 seg offset 绑定 C2，测试分组无 pad 聚合，相同注意力定义 | P107 SlotKV 混龄 padding；P280 真实调度回放 | padded SDPA、无 pad 逐行；FlashInfer 未安装 | 逐行启动抵消省 padding。FlashInfer 未装，不能将对照结果推广到成熟 ragged kernel。 |
| J11 | 同条件且 token 前缀逐字一致才复用页，分叉复制最后不完整页 | P216 AR-Fixed-K2 搜索，P107 KV，历史 N20 状态 | 独立缓存、全 Token Trie、普通共享页 | 普通 Trie 比 COW 小，固定页浪费吞噬共享余额。未执行 live beam GPU。 |
| J12 | 阶段锚点完整 C2 checkpoint 加尾部重放和计数 RNG，KV 仅容量走查 | P290 N01 未执行；不等同 I04 生成修复 | 完整前缀重放、全量保存、Offload 参考 | 间隔恢复换取更小快照，恢复时间不赢全快照。真实交易恢复、跨设备迁移和 I/O 未计。 |
| J13 | 逐步 Token、计数器及 mask 哈希，摘要链发现首个边界 | P289 I18 搜索错误，本项只复放和定位 | 完整 mask 日志、裸 token、普通 replay | 无真实新增故障，保留为追溯工具；故障注入不等同生产复现。 |
| J14 | 并行 8 端点覆盖下界，按合法位批处理 set bit，原生状态仍保留 | P290 I08 是 CUDA 状态、I14 是状态复用 | 现有优化 scalar C++、向量化；GPU 正式兼容未测 | 只验证 mask 热路径，完整 parser、跨设备以及生产桥接时间未通过；经典 SIMD 适配原创性弱。 |
| J15 | 把相位写入模板，加载时按 selector 派发，探测去分支上界 | P173 F04 编译 cutoff、P290 I14 投影 | 手工 C++ scalar SIMD，Gram2Token 机制核查 | 减少相位条件的候选未表现稳定增量。这里是静态模板先导，运行时 JIT 未实施；考虑编译费用仍先停止。 |
| J16 | 每完成一边更新规范端点与平移标号，多重边留存；独立段解析复核 | P96 full rebuild；P123 多重边与 P124 规约 | 全量 parser、现有 P96、增量 parser | 解析更慢；缺跨后缀可重用的连续几何，未改 P96 或重建新 CIF。 |
| J17 | 每 worker 一队列，本地空则窃队末，所有服务不删 | P173 T01 流水开销，P290 I15 单队列 | serial、静态池、共享 FIFO | 理想重放对动态 FIFO 几乎持平；未做 NUMA/活体进程池或 worker 利用率独立测试。 |
| J18 | 用 ∣∣L⁻¹∣∣_F 给全格点枚举有限球界，解析斜晶胞加护栏 | P96 geometry_constraints 不同尺寸护栏 | Pymatgen、ASE 实现、GPU 27 镜像 | 当前样本简单，精确枚举更贵。完整 P96 geometry 和复杂斜格点吞吐未证明。 |
| J19 | FP32 解后用残差乘精确保守逆范数上界，不满足则回退 FP64 | P96 matrix_solver，P6/P7 优化器成本 | FP64、FP32、固定一次精化 | 逆范数证书的成本高于直接求解。固定一次 refinement 更便宜但仍需误差护栏。 |
| J20 | 有界未完成重建队列阻塞生产者，保留全部请求 | P173 T01，P290 I15 不含跨阶段多池 | 无界 FIFO、不同固定容量、异步共享池 | 可降低队列峰值；真实串流、CPU/GPU idle 和逐请求 ALIGNN 缺数据，无实测端到端收益。 |

[论文、方法段与作者实现](../P292_literature_audit/P292_Literature_Audit.md)。
