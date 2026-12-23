# P403 物理评价计数

| 独立计数 | 单位与事件 |
|---|---|
| logical_fun_requests / gradient_requests | 优化器向 ScalarFunction 联合请求一次，包含命中缓存和失败请求。初始 eager 求解器准备另记为实际计算 |
| physical_scalar_evaluations | 开始后端执行的标量行，每行一单位。向量后端入口按提交行预扣 |
| batch_invocations | 批量调用数，逐批一次。基点仍为标量 |
| perturbation_evaluations | 坐标扰动行数，不含基点 |
| line_search_evaluations | L-BFGS-B 请求 3/302 下的物理行数 |
| cache_hits | 优化器 FG 缓存未触发物理行的请求数 |
| failed_evaluations / retry_evaluations | 失败或未能返回可读数值的已提交行、显式重试实际行 |
| optimizer_nfev / optimizer_njev | 真实 SciPy ScalarFunction 原始计数。协议 A 对 stop 分支公开物理 nfev 并另记 |

强制保留 JSON 事件的测试覆盖正常、拒绝、缓存和失败过程。向量执行异常的未知 Lane 用上界扣款。重放同时输出已知最低行数和不确定行数。此定义的标量目标是 P96 Stage 2 GFN-FF 目标几何拟合，GFN-FF 参数生成、Stage 3 NequIP 等不纳入该 cap。
