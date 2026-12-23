from tables import *
from collections import Counter
data=rows('formal')
stats=[];policies=[]
for n in ('prior','ordinary','manual','auto'):
 direct=[frac(t[n]['rate'],t['fixed']['rate']) for t in data.values()]
 control=[frac(t[n]['rate'],t['six']['rate']) for t in data.values()]
 stats.append([labels[n],f'{min(direct):+.2f}%',str(sum(e>10 for e in direct))+'/6',f'{min(control):+.2f}%',str(sum(e>10 for e in control))+'/6'])
 for stage,d in [('几何','resident_workers/shared'),('P0','p0-resident/worker-1'),('ALIGNN','alignn-resident/worker-1')]:
  items=[read(root(v['block'],v['k'],n)/d/'deferred.json') for v in P['order'] if v['block'].startswith('formal')]
  policies.append([labels[n],stage,str(sum(bool(i['plt']) for i in items))+'/6',str(sum(bool(i.get('sklearn')) for i in items))+'/6' if stage=='ALIGNN' else '—',', '.join(str(x) for x in sorted(set(len(i['trace']) for i in items))),f"{st.mean(i['elapsed'] for i in items):.3f}"])
(F/'Mechanism.md').write_text("""# 通过门槛所需的最小已测组合

在同一次正式测量里逐个复核预先列明的消融臂。自动版始终是正式主方法。表中其他版本用于解释贡献，未替换申报方法。
"""+table(['六选三上的对照','对固定最小增益','过 10%','对原六最小增益','过 10%'],stats)+"""
单独采用无裁剪底座，在本次六个正式块就已越过两项速度线。D4 共享和 P0 仅取能量在本轮一起启用，无法继续拆出各自净贡献，也不能外推某一个子模块必需。

## 实际依赖状态
"""+table(['方法','阶段','已载入 pyplot','已载入 sklearn','每组拦截事件数','初始化均秒'],policies)+"""
依赖状态在初始化结束时采集。拦截次数含能力标志读取，不代表独立依赖数量。原 I11 和自动版均避免了三阶段 pyplot 的冷加载，均仍加载 sklearn。两者在 ALIGNN 推迟的是不同符号。普通延迟加载避开了 ALIGNN 的两类库，几何与 P0 仍由其他路径载入绘图库。

自动版在固定环境里给出了与原 I11 相似的实际加载结果。相对普通延迟加载，自动版更早完成几何准备，但最后一个 B3 槽之后的平均等待更长。阶段提速未全部保留至最终交付。跨版本迁移、不同工作负载下的自动选择价值和普遍最优性均未验证。
""")
