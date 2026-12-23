from tables import *
r=rows('formal')
def influence():
 vals=[]
 def pooled(n,keep):return combine([r[z][n] for z in keep])['rate']
 for group in [None]+list(r):
  keep=[k for k in r if k!=group]
  vals.append(['全六组' if not group else '去掉 '+label(group)]+[f"{frac(pooled('auto',keep),pooled(n,keep)):+.2f}%" for n in names[:-1]])
 return table(['仅敏感性复算']+[labels[n] for n in names[:-1]],vals)
def case():
 vals=[]
 for n in names:
  row,=[v for v in slt if v['case']=='JVASP-96922' and v['arm']==n and v['slot']=='2']
  p=root(row['block'],int(row['k']),n)/f"pool_{int(row['pool']):03d}/draw-002/receipt.json"
  rec=read(p);t=rec['result']['diagnostics']['phase_seconds']
  vals.append([labels[n],row['input'][:10],row['solver_digest'][:10],f"{float(row['seconds']):.3f}",f"{t['get_inner_p_target']:.3f}",f"{t['lbfgsb']:.3f}",f"{t['relax']:.3f}"])
 return table(['方法','输入哈希前缀','轨迹签名前缀','整槽秒','内积目标秒','L-BFGS-B 秒','弛豫秒'],vals)
(F/'Sensitivity.md').write_text("""# 长尾与敏感性复算

正式验收使用全部六组。以下诊断不用于择优、改门槛或替换数据。

## D 组 JVASP-96922 的第三槽
"""+case()+"""
原六候选该槽测得 6.449 秒，自动版和原 I11 各约 4.16 秒。耗时差集中在 get_inner_p_target。六候选各臂调用相同的冻结内核，此处没有改造求解器。测到该段耗时波动，无法仅凭单次配对把原因归给导入策略、硬件或系统调度。输入摘要和求解签名只展示前缀，核验使用完整值。各段未列出的初始化和其他过程也包含在整槽时间内。

## 逐组留一敏感性

每一列均为自动版相对表头方法的合并吞吐变化。去掉一个组成块时同步去掉所有臂的该组，保留另外五个配对。若正负号随单组变化，应降低对该项增量的把握。
"""+influence())
