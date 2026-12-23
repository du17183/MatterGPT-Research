# P406 算法伪代码

    OrderedFG(x, f, bound, eps, K, mode, ledger):
        shifted ← scipy_bound_aware_1_sided_points(x, bound, eps)
        delta ← shifted - x using FP64
        require all delta finite and nonzero
        if mode is strict: reserve(1 + size(x))
        charge one row and compute base ← original_f(x)
        allocate values indexed by original variable id
        for block of coordinate ids with at most K rows:
            points ← replace one coordinate per row
            dispatch and charge the started rows
            terms ← construct P96 metric, arcs, Gram and active pair distances
            for each row: evaluate original per-term expression and ordered fold
            scatter returned values by original variable index
        g ← (values - base) / delta
        require all rows present and (base, g) finite
        commit complete FG
        return (base, g)

L-BFGS-B 模式 A 依据物理评价计数通过原生 NEW_X 分支判断 maxfun。模式 B 如果完整下一组无法预留，返回最后接受的状态，或在没有接受迭代时返回已经完整计算的起点。起点也没有完整评价则报告失败。异常中止须结算已经派发的行且不提交半组梯度。若使用持久日志，崩溃恢复时将尚未确认的在途块按上界记账。
