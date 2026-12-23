# 三轮筛查与端到端复现

从 MatterGPT 重建工作区执行。沿用各目录 config/live-seal.json 记录的组别、模型、种子与组成，不重新抽取名单。第 37 与 39 轮使用原权重和原函数 C2、B3、E3、D4。固定共享快版依其历史配置实际生成三条。等预算原六候选和两个新方法各生成六条，并提交固定三个 B3 槽。下列 GPU 命令用新运行目录，保留原始实测收据。

```bash
base=work/innovation-research/experiments
for n in 37 39; do
  bash "$base/innovation2-cross-wave$n/src/run_dev.sh" repeat01
done
```

以下命令复算已发布的一轮 CPU 证据和原始端到端审计。前两个新方法的 GPU 输出保存在第 37 与第 39 轮 raw。第 38 轮只有 CPU 回放收据。

```bash
base=work/innovation-research/experiments
python3 -B "$base/innovation2-cross-wave37/src/portfolio_screen.py"
python3 -B "$base/innovation2-cross-wave37/src/sequence_screen.py"
env CUDA_VISIBLE_DEVICES='' MPLCONFIGDIR=/tmp slices-inverse-generation/.venv-rebuild/bin/python -B "$base/innovation2-cross-wave37/src/crossover_screen.py"
for entry in '38 screen' '38 ratio_screen' '39 screen'; do
  read -r n script <<< "$entry"
  env CUDA_VISIBLE_DEVICES='' MPLCONFIGDIR=/tmp slices-inverse-generation/.venv-rebuild/bin/python -B "$base/innovation2-cross-wave$n/src/$script.py"
done
for info in '37 splice' '39 switch'; do
  read -r n arm <<< "$info"
  root="$base/innovation2-cross-wave$n"
  python3 -B "$root/src/audit_live.py" dev
  python3 -B "$base/innovation2-cross-wave31/src/canonical_audit.py" "$root" "$arm"
done
```

已封存的开发记录用于复算而不改队列。第 37 轮活图交叉替换一个未结束轨迹的片段，重算其KV，保留其它轨迹。第 39 轮可把未结束的奇数槽续写迁移到另一个已冻结检查点，记录两份校验和，已结束槽保留。第 38 轮的残差引导仅作为 CPU 试验，早期单点探针的失败日志保留在技术尝试记录，完成版的整段概率试验及独立似然比实验另有收据。
