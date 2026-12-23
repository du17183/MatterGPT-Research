# P86 外部证据

访问日期 2026-11-28。原文元数据 HTML、实际取得的作者 README/源码片段和正式论文 PDF 分开保存。核对清单 [远程 HEAD](verified_repository_versions.tsv) 只记录从 Git 仓库查询到的源码版本，代码片段按保存在本目录的内容计算 SHA。P86 的 CPU/GPU 实现是函数保持的缩尺适配，运行时未导入这些外部作者脚本。

- mHC 的正式类型与出处为 [ICML 2026，PMLR 306](https://proceedings.mlr.press/v306/xie26aa.html)。可复核 [官方组件](https://github.com/deepseek-ai/TileKernels/tree/370fc7fcc09a6f7ea04679ee65c9a9f3b50f4a18/tile_kernels/mhc)。
- 课程 MTP 为 [ACL 2025](https://aclanthology.org/2025.acl-long.1243/)，已记录 [作者仓库](https://github.com/aynetdia/mtp_curriculum/tree/8a9a453f6412d1cf28a21bf9a6cc40b432eadbcb)。MuToR 为 [NeurIPS 2025](https://proceedings.neurips.cc/paper_files/paper/2025/file/56cbb9d0efc05fb9d266adbf00f8eba7-Paper-Conference.pdf)。
- MBF 的 [出版社检索摘要](https://www.sciencedirect.com/science/article/pii/S0925231226017479) 可核对论文和方法。本地直连全文返回 HTTP 403。原文实验细节和作者官方仓库未核实。P86 的实现辨识为基于摘要描述的机制迁移。
- AdaMTP、FSP、HiRes、VWN 和 DCA 已核对作者论文或正式会议来源。作者发布的可直接运行端到端代码状态按文献表记录。DCA 的公开第三方实现不作为作者证据。
- Hyper-Connections 的 [ICLR 2025 正式论文](https://proceedings.iclr.cc/paper_files/paper/2025/file/f1e8ff97057e0c3f6bcb7018c78d4df1-Paper-Conference.pdf) 附有算法伪代码。未核实作者发布的此版本端到端仓库。社区实现与作者代码分开标记。
