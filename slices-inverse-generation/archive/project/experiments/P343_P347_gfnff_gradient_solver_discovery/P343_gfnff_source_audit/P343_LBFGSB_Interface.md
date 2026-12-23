# SciPy 数值差分和停止

fprime=None、approx_grad=True、m=10、factr=10⁷、pgtol=10⁻⁵、epsilon=10⁻⁸、maxfun=15000、maxiter=15000、maxls=20。每个独立请求产生新内存，未复用 L-BFGS 曲率历史。SciPy 用 2-point 绝对步长和 bound 检查，正向默认，遇上界可以反向或收短；超小增量有替换策略。梯度用同一基点 f0。ftol=factr·eps64≈2.22×10⁻⁹。tol 规则包含相对 f 降低和投影梯度，无异常终止不代表每次都达 gtol。FG_LNSRCH 是新的 F/g 试探请求，和其内部用于形成 g 的 F 次数分项。

[调用](@PROJECT_ROOT@/repositories/SLICES-v4.0.2/src/slices/core.py#L1879) · [SciPy 内核](@WORKSPACE@/alm/.venv/lib/python3.10/site-packages/scipy/optimize/_lbfgsb_py.py) · [差分](@WORKSPACE@/alm/.venv/lib/python3.10/site-packages/scipy/optimize/_numdiff.py) · [L-BFGS-B 论文](https://doi.org/10.1137/0916069)
