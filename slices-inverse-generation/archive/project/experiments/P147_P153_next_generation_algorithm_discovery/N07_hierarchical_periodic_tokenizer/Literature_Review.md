# 层次周期事件 Tokenizer原始文献

核查时间 2026-12-02（中国标准时间）。作者实现页面与无法核实的代码单独标注。

- **Neural Machine Translation of Rare Words with Subword Units**，Rico Sennrich, Barry Haddow, Alexandra Birch，2016，ACL，10.18653/v1/P16-1162。用频繁对合并以缩小序列，机器翻译。普通 BPE 是强对照；N07 的边事件联合概率仍有局部条件依赖及精确 C2 转移。 [论文](https://aclanthology.org/P16-1162/) · [代码](https://github.com/rsennrich/subword-nmt/blob/master/subword_nmt/learn_bpe.py)
- **Invariant Tokenization of Crystalline Materials for Language Model Enabled Generation**，Keqiang Yan 等，2024，NeurIPS，arXiv:2503.00152。对晶体进行可逆/不变序列化，晶体生成与条件任务。其他表示先例；N07 保留原 SLICES 逐字节拓扑，压缩单个周期事件的主干步数。 [论文](https://proceedings.neurips.cc/paper_files/paper/2024/hash/e23133d34964a0a09f6d076fc4b922a4-Abstract-Conference.html) · [代码](https://github.com/YKQ98/Mat2Seq)
