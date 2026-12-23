# 在新服务器重建 MatterGPT / SLICES

从 GitHub 固定版本恢复 C2、B3、P96 和 P115。以下命令以 Linux x86-64 CPU 为基线。原机器的 GPU 延迟和跨机位级确定性需重新验证。

## 代码与依赖

    git clone https://github.com/du17183/slices-inverse-generation.git
    cd slices-inverse-generation
    git switch --detach new-server-rebuild-20261210-v2
    python3.10 -m venv .venv-rebuild
    source .venv-rebuild/bin/activate
    python -m pip install --index-url https://download.pytorch.org/whl/cpu 'torch==2.9.0+cpu'
    python -m pip install --index-url https://pypi.org/simple -r environment/rebuild-cpu.lock
    python -m pip check

参考环境使用 Python 3.10.12、GCC 11.4 和单线程 BLAS。系统还需要 Git、GitHub CLI、GCC 及 Linux coreutils。每条执行命令使用尚未创建的输出目录。失败证据保存在该次运行的目录中。

## 公开实验复算与三个权重

    bash scripts/rebuild_new_server.sh verify run-verify
    bash scripts/rebuild_new_server.sh fetch run-fetch
    SLICES_UPSTREAM="$PWD/run-fetch/assets/SLICES-v4.0.2" \
      MATTERGPT_WEIGHTS="$PWD/run-fetch/assets/weights" \
      bash scripts/rebuild_new_server.sh cli-smoke run-generation

verify 校验封存 SHA256，核验 C2/D4 接口，复算 P115、B3 和 P410 的公开证据。fetch 下载并核验三个冻结权重、公开 CIF 和历史证据，并恢复 SLICES v4.0.2 提交 94ef8e079b69c37138159805e3c701b8df87a5d7。cli-smoke 对每份权重各执行一个冻结 CPU 请求。

## P96 精确力势与原始队列

两份冻结 NequIP TorchScript 的名称和 SHA256 在 [模型资产清单](../archive/project/experiments/P443_P445_final_repository_audit/P444_Model_Weight_Manifest.csv)。可从受控迁移包取得原文件，或按 [NequIP OAM 官方发布](https://zenodo.org/records/18775904) 固定版本重编译并建立等价回归。下述命令校验原文件的确切 SHA256。

    SLICES_UPSTREAM="$PWD/run-fetch/assets/SLICES-v4.0.2" \
      GENERATION_JSON="$PWD/run-generation/generation.json" \
      SLICES_NEQUIP_MODEL_S="/absolute/path/to/frozen-S.nequip.pth" \
      SLICES_NEQUIP_MODEL_L="/absolute/path/to/frozen-L.nequip.pth" \
      bash scripts/rebuild_new_server.sh p96-smoke run-physics

P96 冒烟在本地克隆建立元素参考能文件的链接，并核对上游提交和文件 SHA256。原科学代码和已跟踪文件保持原样。P116、P406、P410 的全量复跑还需按 [数据资产清单](../archive/project/experiments/P443_P445_final_repository_audit/P444_Dataset_Manifest.csv) 恢复原始请求、端点和评价器。图表复算、模型冒烟、单例重构和全量复跑的证据范围不同。旧环境的绝对路径需要在新运行配置中替换。
