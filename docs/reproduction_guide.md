# 运行边界与复算

## 可脱离原目录运行

在全新克隆根目录先运行 python3 scripts/verify_tree.py，再执行 python3 -I scripts/recheck.py。后者由成对记录重算 P406、W46、W47、D4、I11 与更强对照。安装 [CPU 依赖](environment_setup.md)后运行以下命令。

~~~bash
PY="$(command -v python)" bash scripts/reproduce.sh
~~~

[入口](../scripts/reproduce.sh)使用隔离 Python、单线程 BLAS 和禁用 CUDA 的进程。它依次检查数值结果、旧测试、P115 选中 ID 与统计、实际 C2 与 B3 核心、E3 双向匹配、D4 筛选和系统开关，再复算 R5 的统计与轨迹。测试会在历史目录的 build 子目录生成两个本地动态库，在 R5 的 results 写出区间。它不运行完整求解器或再训练。

## 需本地资产的原运行方式

在独立副本操作，先用[恢复程序](../scripts/restore_pack.py)提取原文件，以保留历史配置散列。依据版本恢复上游、数据、编译器、环境和代理，检查历史绝对路径及主机资源前提。不要在冻结输出上重新跑。仅在需要镜像布局且目录缺失时运行 python3 scripts/compat_paths.py。此脚本只补两个相对链接，不还原动态数据。

* 原始训练的[双属性示例](../vendor/SLICES-v4.0.2/MatterGPT/1_train_generate/5_train_eform_bandgap.sh)要求同级 0_dataset 的训练与验证 CSV，第 0 列 SLICES，第 1、2 列属性。进入 1_train_generate 运行 bash 5_train_eform_bandgap.sh，检查生成的词表、配置和输出权重。它是上游示例，与三份 P115 权重的训练谱系分开。
* 在相同工作目录且具备本机训练产物时，bash 6_generate_SLICES_eform_bandgap.sh 调用原采样器。条件、样本和步长只对应示例。[P116](../slices-inverse-generation/archive/project/experiments/P116_independent_target_generalization/src)使用独立对齐运行器及对应 runtime.sh，重建实际提示和随机带后再执行。标准 GPU 入口需要完全恢复，不能把 run.py 的存在解释成 GPU 已测试。
* 原版[解码](../vendor/SLICES-v4.0.2/MatterGPT/2_decode/1_decode.sh)与 [P406](../slices-inverse-generation/archive/project/experiments/P401_P406_ordered_fp64_algorithm_refinement/src)分别保留。原工程恢复成功后，从 slices-inverse-generation 目录执行 bash .rebuild_local/run-pipeline-smoke.sh local_runs/run-fetch-resumed /绝对路径/全新结果目录，可将一次完整请求扩展到八选三。要求脚本配置中的 CPU 解释器、SLICES、外部可执行文件、属性与松弛权重就绪。
* 历史原型先读 [220 项映射](../results/Batch01_11_220.csv)，根据 run.py 参数和每批 Reproduction 文档恢复共享入口。Batch09 I17/I18 使用 correction 下的覆盖逻辑。Batch14 需核对 config 中两份训练前校验清单后方可运行 [train.sh](../work/innovation-research/experiments/innovation2-batch14/src/train.sh)，本轮未执行。
* [绘图](../outputs/Thesis_R5_Linux/figure_sources)从 R5 目录读取 figure_data、evidence，图件与源文件对应见 [Figures](../outputs/Thesis_R5_Linux/docs/Figures.csv)。可在副本内用 python3 figure_sources/methods.py、python3 figure_sources/phase1.py 和 python3 figure_sources/additions.py 重绘。字体与排版工具需另装，原稿和学校模板需单独恢复。本次核对输入与已生成的 22 张 SVG，未重排论文。

查看[代码检查](../Source_Code_Coverage.csv)、[静态导入](../results/Imports.csv)、[路径线索](../results/Path_Audit.csv)和[配置解析](../results/Configuration.csv)。动态导入、硬件、运行后生成的文件和外部服务没有通过静态检查得到保证。
