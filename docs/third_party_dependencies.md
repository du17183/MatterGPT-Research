# 上游和引用

|来源|本项目用途|归档方法|
|---|---|---|
|[SLICES](https://github.com/xiaohang007/SLICES)|SLICES 编解码、上游 MatterGPT 训练及生成示例|[固定源码子集](../vendor/SLICES-v4.0.2)来自 94ef8e079b69c37138159805e3c701b8df87a5d7，保留 [LGPL 2.1](../vendor/SLICES-v4.0.2/LICENSE)，完整仓库由原地址按提交恢复。|
|[独立 MatterGPT](https://github.com/YuanNang/MatterGPT)、MatGPT、SLICES-PLUS|历史基线，不能和 SLICES 仓库内的同名实现混用|见[精确提交与许可](../slices-inverse-generation/manifests/UPSTREAMS.csv)和[许可副本](../slices-inverse-generation/third_party/licenses)。|
|[PyTorch](https://github.com/pytorch/pytorch)、[SciPy](https://github.com/scipy/scipy)、[NumPy](https://github.com/numpy/numpy)、[pymatgen](https://github.com/materialsproject/pymatgen)|生成、数值求解、结构和匹配|按[环境清单](environment_setup.md)安装，保留试验适配层。|
|[ALIGNN](https://github.com/usnistgov/alignn)、[NequIP](https://github.com/mir-group/nequip)|独立属性和势模型依赖|权重、训练数据许可和软件许可分开检查。|

历史研究快照中的外部代码保留原署名和许可证。自研部分不向第三方授予新的分发许可。外部库的未授权内容、完整语料和商业字体不作为 Git 包的一部分。历史校验结果参见[原许可审计](../slices-inverse-generation/LICENSE_AUDIT.md)。

引用时标注《材料逆向生成研究》、本仓库标签和实际提交、实验编号、数据版本与硬件。按实际使用的上游版本引用其原论文，原型参考来源见[目录](algorithm_catalog.md)。独立复现应注明条件提示和对照臂。
