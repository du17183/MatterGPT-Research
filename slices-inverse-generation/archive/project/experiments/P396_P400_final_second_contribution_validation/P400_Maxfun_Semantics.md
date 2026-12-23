# P396 SciPy 1.15.3 停止语义

运行时使用 SciPy 1.15.3。冻结 P96 调用的 m=10、factr=10^7、pgtol=10^-5、epsilon=10^-8、maxfun=maxiter=15000、maxls=20。ftol = factr × eps(float64) ≈ 2.220446049e-9。变量上下界来自同一 initialize_x_bounds，步长沿当前界调整并使用实际浮点差分分母。L-BFGS-B 内核、线搜和物理目标沿用原 P96。

- 协议 A 在完成 NEW_X 后按独立物理计数做 > 检查，重现 SciPy 的延期 maxfun 停止语义。迭代内部梯度或线搜索允许同样越过名义 15,000，实际数量始终报告。
- 协议 B 在任何完整基点加扰动组启动前检查实际剩余数。下一组装不下时返回最后接受的迭代、已有 f 与已有 g。若连首组都装不下，报显式失败。本次另用 100 的小上限验证原子组不越界。

SciPy 原生有限差分会增加 ScalarFunction 每次目标执行的 nfev。MemoizeJac 封装的 f,g 联合回调对外一次，内部 d 个探针不会自动加 d。协议 A 将计数器接到同一个 nfev 判断点，保留原迭代边界。 [SciPy 1.15.3 文档](https://docs.scipy.org/doc/scipy-1.15.3/reference/generated/scipy.optimize.fmin_l_bfgs_b.html)
