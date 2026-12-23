# CPU 历史计数列修正

带活动行压缩版本的最初 CPU 第二阶段记录把 suffix_dense_rows 同时用逐步递增与 Counter.update 拷贝累计，造成该字段恰好重复计数。输出 Token、阶段、物理 suffix_steps、显存与时间不受影响。compute-2 的静态/压缩批量计时原始数据保留，分析分别用静态 suffix_steps×batch、压缩口径原记录的一半复算真实行数。定时协议、测量值和方法状态未改变。compute-1 核心独立队列跨脚本版本，静态批行数统一直接从物理调用数乘批大小读取。
