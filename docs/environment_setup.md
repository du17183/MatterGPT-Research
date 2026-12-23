# 分环境恢复

在 64 位 Linux 上从干净目录建立 CPython 环境。离线最低复算用标准库即可。完整测试使用 Git、Bash、GCC 13、libm、标准 C 头文件、CPython 3.10.22 与 CPU 科学计算栈。系统层还需可用的 libstdc++ 和 OpenMP。若使用 Conda，可从仓库根运行 conda env create -f environment.yml。以下命令与 Conda 二选一。

~~~bash
python3.10 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
PY="$(command -v python)" bash scripts/reproduce.sh
~~~

|场景|现场包版本快照|特别要求|
|---|---|---|
|核心 CPU|[cpu.lock](../environment/cpu.lock)|NumPy 2.2.6、SciPy 1.15.3、pandas 2.3.3、PyTorch 2.9.0+cpu 和 pymatgen 2025.6.14。CPU 脚本将 vendor 的 SLICES 路径显式加入导入范围。|
|GPU 生成|[gpu.lock](../environment/gpu.lock)|PyTorch 2.9.0+cu128、CUDA Runtime 12.8。另建环境，从官方 cu128 索引安装匹配 torch 包，检查驱动。|
|ALIGNN 属性|[alignn.lock](../environment/alignn.lock)|ALIGNN 2024.12.12、DGL 1.1.3、PyTorch 2.2.1+cpu、NumPy 1.26.4。模型和预处理规则一并恢复。|
|求解对照|[原环境](../environment/W44-Eorig.lock) · [E0](../environment/W44-E0.lock) · [E1](../environment/W44-E1.lock)|分别建立。E1 为 SciPy 1.16.3，workers 支持不可从旧版假定。|
|TorchSim 试验|[torchsim.lock](../environment/torchsim.lock)|特定分支。不得覆盖 CPU 依赖。|

将对应 lock 交给独立环境的 pip install -r，并对 CPU 或 CUDA 包另指定 --extra-index-url https://download.pytorch.org/whl/cpu 或 https://download.pytorch.org/whl/cu128。快照反映现场版本，未验证所有历史 wheel 仍可从网络取得。恢复涉及硬编码前缀的旧脚本时先检查 [路径表](../results/Path_Audit.csv)。输出路径、相对工作目录和延迟生成的文件也会出现在该表。仅在还原历史数据后使用原来的调度器，勿在主机上直接执行旧进程管理和远程同步脚本。

[包清点](../environment/installed.csv)与[RECORD 差异](../environment/modified.csv)只比较有记录的源文件。无可用元数据的旧环境、动态补丁和系统二进制不能据此认定为原版。原编译参数和本地适配位于 [恢复适配器](../slices-inverse-generation/.rebuild_local)、[C2](../slices-inverse-generation/archive/project/experiments/P30_constrained_curriculum/src) 和 [W47](../work/innovation-research/experiments/innovation2-b3-ablation-wave47/src)。绘图另外需要 Matplotlib、Pillow、FontTools、Fontconfig 和可用的 CJK 字体。商业字体不随库提供。
