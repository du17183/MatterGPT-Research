# 01　运行环境

[本机探测](logs/environment.txt)与[推理日志](logs/inference.log)记录实际版本。Intel Core i9-14900K、RTX 4090，GPU 运行时 torch 2.9.0+cu128，CUDA 12.8。参考环境 CP 为 Python 3.10.22、NumPy 2.2.6、SciPy 1.15.3、pymatgen 2025.6.14、torch 2.9.0 CPU、NequIP 0.17.1。ALIGNN 独立 AP 使用 NumPy 1.26.4、ALIGNN 2024.12.12、DGL 1.1.3。统计与绘图用 E1 Python 3.12.3。Office 输出采用 python-docx、artifact-tool 和 LibreOffice。脚本 src/env.sh、runtime.sh 提供路径和单线程环境。构建缓存均在 build。

原始 SLICES v4.0.2 来源版本按恢复锁 94ef8e079b69c37138159805e3c701b8df87a5d7，实际模型文件 SHA256 706e9651c0bf704d001d508593deec5cb0b85416605f2553738e3bf7745464cc。三份权重分别核 seed、步数、模型版本、SHA，按 base. 前缀严格载入，未训练。P116 新机参考调用和 W46 的现代 SciPy workers 环境不是同一 Python，严禁横向相减。原 GPU H20 与新 GPU 的时钟也不可换算。
