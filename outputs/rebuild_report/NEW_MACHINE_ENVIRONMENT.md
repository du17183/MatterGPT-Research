# 新机硬件与环境

| 项目 | 本机检查 |
| --- | --- |
| 系统 | Ubuntu 24.04.5 LTS，Linux 7.0.0-44-generic，x86-64 |
| CPU | Intel Core i9-14900K，24 物理核，32 逻辑线程 |
| 内存 | 62 GiB，初查可用 58 GiB，8 GiB swap |
| 存储 | 工作区位于 ext4，初查约 3.4 TiB 可用 |
| GPU | NVIDIA GeForce RTX 4090 × 1，24,564 MiB |
| 驱动 | NVIDIA 620.73.04，宿主机 `nvidia-smi` 报告 CUDA 兼容上限 13.5 |
| 系统工具 | 系统 Python 3.12.3，Git 2.43.0 |
| 隔离解释器 | 由工作区 uv 0.13.14 安装的 CPython 3.10.22 |
| 本地开发工具 | Ubuntu GCC/G++ 13.3.0，GNU Make 4.3，GitHub CLI 2.45.0 |
| CPU 环境 | 项目 `.venv-rebuild`，以 `environment/rebuild-cpu.lock` 为依据 |
| GPU 环境 | 项目 `.venv-gpu`，PyTorch 目标版本 2.9.0+cu128 |
| ALIGNN 环境 | 项目 `.venv-alignn`，使用私有库的 `alignn-cpu-observed.lock` |
| 线程设置 | 官方 CPU 入口设置 `OMP_NUM_THREADS=1`、`OPENBLAS_NUM_THREADS=1`、`MKL_NUM_THREADS=1` |

默认命令环境屏蔽 GPU 设备节点。NVIDIA 硬件、显存和驱动由宿主机权限检查，GPU Python 验收以 [运行结果](GPU_Smoke_Results.md) 为准。

系统缺少预装 Python 3.10、GCC 和 GitHub CLI。解释器及工具依赖安装在工作区。本地 GCC 能以 `-fno-fast-math -fno-builtin-pow -ffp-contract=off` 编译并加载独立的 C 动态库。冻结 B3 验证器的实际命令以 [CPU 检查](CPU_Verify_Results.md) 为准。

[硬件与系统命令输出](evidence/host.txt)
