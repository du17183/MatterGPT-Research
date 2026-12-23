# 样本、数值合同与保留问题

本轮在 compute-1 处理固定 60 条开发样本。60 条剖析、48 条强基线和 24 条 Q06 两臂对照都有原始请求和输出。P96 重建资格和失败语义保留。B6 是源自 P351 的内部执行标签，相当于本轮 B3 有序 FP64 差分。D01 与 CPU 批实现均由历史只读复用。Q06 只改 vendor libgomp 调用区的线程设置。两核实验选择不同物理核，CPU 亲和性不等于宿主资源排它。

P337、P342、P347、P352 的 SHA256SUMS 已核验。三处独立确认档案引用同一 64 请求清单，request、input SHA、graph SHA、E2 四类身份都与当前开发不交。独立结构未重新提交。P146 Final 未访问。修改限定于本实验目录，无生成、重训、DFT、替换 checkpoint 或提交。

SIGALRM 与 worker 90 秒 hard deadline 沿用。60 条剖析有 44 UNIQUE_CIF、9 PARAMETERIZED_FAMILY、5 INVALID_STRUCTURE、1 NUMERIC_FAILURE、1 CELL_COLLAPSE。历史 failure 的开发分层包含旧其他方法失败但 P96 可输出的例子，沿用原分层。

P353 通过 native 边界和三个 LAPACK 例程拆分时间。其它符号层无法靠现有 ABI 继续归因。vendor commit 远端页面在本工具中无法直接访问，复现身份来源是本地 portable_manifest 及原二进制指纹。SLICES 与 GFN-FF 原论文通过可访问论文索引和 DOI 核对。

Q09 真周期枚举模型输出误差与参考顺序变动同时出现，无法分离核层归因。Q13 的 2L 邻接半径假定纯局部能量求和，90 帧已经全图饱和。Q11 真实首末图未触发多分量。Q19 使用真实时耗轨迹重放，调度实体未跑。后续 20 个方向均未测试。
