# L-BFGS-B 实际收敛

18/24 请求进入求解器。记录 50,953 次目标、1,100 次 FG 请求、1,082 个 FG_LNSRCH 试探、946 个接受迭代。观测异常线搜索终止 0。试探次数与行搜索区间数分开，已接受迭代含不止一次试探的情况。任务计数基于实际 SciPy reverse-communication 整数码。终止分布为 {'CONVERGENCE: NORM OF PROJECTED GRADIENT <= PGTOL': 3, 'CONVERGENCE: RELATIVE REDUCTION OF F <= FACTR*EPSMCH': 15}。相对 f 达标单独触发早停，不能等同于投影梯度达标。 [逐结构](P340_LBFGSB_Profile.csv)

Gauss–Newton 近似的对角尺度比中位 173，最大 1.27e+13。这是对所选残差构造的尺度诊断，未估计真实非凸 Hessian 全谱。两个有限差分步长的差异和分支签名在条件表。实际非键距离槽/稠密矩阵的中位占比 21.78%，值得以冻结目标测试精确的需求裁剪。 [数值条件](P340_Numerical_Condition.csv)

补测 P6 解析梯度在盒内自由变量上的中心差分，36 个端点中 24 个有至少两个可用自由变量且分支未移，12 个自由变量不足。归一化绝对 Hessian 非对角项的结构中位数再取中位为 0.381，最大值的结构中位为 0.851。两尺度相对不一致中位 1.63e−10，阈值截断后的绝对特征值比中位 199，部分近似包含负曲率。它是 P6 光滑支上的局部耦合诊断，不能证明原生数值目标的精确 Hessian 或批准跨结构传递拟牛顿历史。 [曲率明细](P340_Local_Curvature.csv)
