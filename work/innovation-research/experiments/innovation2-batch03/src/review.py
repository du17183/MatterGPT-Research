from catalog import *
from collections import Counter
def run():
 t=read(A/'blocks.json')
 speed=read(A/'speedproof.json')['I11']
 keys=('valid','eform','gap','joint')
 zh=('合理','形成能','带隙','去重联合')
 rows=[];proof=[];report=[]
 checks=Counter()
 def fmt(a):return '/'.join(str(a[q]) for q in keys)
 def gain(u,v):return 100*(u['rate']/v['rate']-1)
 def stamp(a):return f"{a['unique']} / {a['seconds']:.3f} / {a['rate']:.2f}"
 def savecsv(path,values):
  with (A/path).open('w') as f:
   w=csv.DictWriter(f,fieldnames=values[0]);w.writeheader();w.writerows(values)
 for k,r in t.items():
  if 'I11' not in r:continue
  g,i=k.split(':');z=g.split('-')[0];u=r['I11'];s=r['six'];f=r['fixed']
  assert all(u[q]==s[q] for q in keys+('unique','tok','steps','native','proposals','reconstructed'))
  limit=f['seconds']*u['unique']/(1.1*f['unique'])
  fails=[c for q,c in zip(keys,zh) if u[q]<f[q]]
  same=gain(u,s);vsfixed=gain(u,f);lapse=u['seconds']-limit
  checks[z]+=1
  if z=='formal':
   lines=['吞吐']*(vsfixed<=10.)+fails
   report.append([g[-1].upper()+(' *' if g[-1] in 'ef' else ''),stamp(f),stamp(s),stamp(u),f'{vsfixed:+.2f}%',f'{same:+.2f}%',fmt(f),fmt(u),'、'.join(lines) or '过'])
  rows.append(dict(block=k,seed=rosters()[g]['seeds'][int(i)],fixed_R=f['rate'],six_R=s['rate'],I11_R=u['rate'],I11_vs_fixed=vsfixed,I11_vs_six=same,max_wall_exclusive=limit,over_s=lapse,quality_decreases_vs_fixed=' '.join(fails),fixed_quality=fmt(f),I11_quality=fmt(u),six_quality=fmt(s),diagnostic=g in ['formal-e','formal-f']))
  for j in range(8):
   p=root(g,i,'I11')/f'pool_{j:03d}'
   v=root(g,i,'six')/p.name
   for name in ['pools.json']:
    if not (p/name).exists():
     assert not (v/name).exists();continue
    for a,h in zip(read(p/name)[0]['rows'],read(v/name)[0]['rows'],strict=True):
     assert a['valid']==h['valid']
     if not a['valid']:continue
     assert a['cif_sha'] and a['cif_sha']==h['cif_sha']
     files=[Path(m['cif']) for m in (a,h)]
     assert all(f.is_file() and hashlib.sha256(f.read_bytes()).hexdigest()==a['cif_sha'] for f in files)
     assert all(a[q]==h[q] for q in ['P0','eform','gap','e3','eform_hit','gap_hit','joint'])
     proof.append(dict(block=k,pool=j,draw=a['draw'],id=a['id'],cif_sha=a['cif_sha'],same_bytes=files[0].read_bytes()==files[1].read_bytes(),P0=a['P0'],eform=a['eform'],gap=a['gap']))
 assert all(m['same_bytes'] for m in proof) and len(proof)==sum(a['I11']['valid'] for a in t.values())
 assert all(all(v[y] for y in ('rows_equal','distance','order','cif_equal','p0_equal','alignn_equal','e3_equal')) for v in speed) and len(speed)==8*len(rows)
 savecsv('formal-guard.csv',rows);savecsv('bytes.csv',proof)
 assert checks==dict(dev=4,confirm=4,formal=6)
 assert read(A/'formal-verdict.json')['I11']['early']=='strict group failure formal-d'
 assert read(A/'confirm-verdict.json')['I11']['go'] and not check(t,'formal','I11')['go']
 stages=[]
 for phase,label in [('dev','开发'),('confirm','独立确认'),('formal','六组合计，仅描述')]:
  u,s,f,c=[total(t,phase,n) for n in ('I11','six','fixed','mle')]
  stages.append([label,stamp(f),stamp(s),stamp(c),stamp(u),f'{gain(u,f):+.2f}%',f'{gain(u,s):+.2f}%',fmt(u)])
 d=next(m for m in rows if m['block']=='formal-d:0')
 formalrows=[m for m in rows if m['block'].startswith('formal')]
 ns=sum(v['I11_vs_fixed']>10 for v in formalrows)
 npass=sum(v['I11_vs_fixed']>10 and not v['quality_decreases_vs_fixed'] for v in formalrows)
 guard=sum(not v['quality_decreases_vs_fixed'] for v in formalrows)
 perf=table('阶段|固定快版|原六候选|读出 MLE|I11|对固定|对六|I11 质量',stages)
 detail=table('组|固定快版|原六候选|I11|对固定|对六|固定质量|I11 质量|未过项',report)
 summary=f"""**Batch03-I11 开发、独立确认均通过，正式 STOP。** 六个面板中 {ns}/6 组吞吐超过固定共享快版 10%，{guard}/6 组质量护栏通过，{npass}/6 组同时达标。按预注册的逐组规则，一组失败即不能通过。D 组在前三组通过后触发停止。星号标出保持原组成、种子、顺序和预算补齐的诊断组，未改判，未重跑 D。

表中各方案依次显示合理唯一 CIF 数、冷启动至最后一份 D4 的秒数、每分钟交付数。质量依次为合理数、形成能命中、带隙命中、去重联合命中。每组 24 个 B3 槽，前 3 项分母按槽计。固定快版原生使用 3 条提议，其他各臂使用 6 条。开发与独立确认分别有 16 个组成、两条随机带，六个正式组分别为 8 个新组成和各自封存的一条随机带。全部使用 9301，未覆盖其他 checkpoint。

{perf}
{detail}
D 组同为 17 份，I11 对固定提高 {d['I11_vs_fixed']:.3f}%。按实际产出，若要严格达标，用时须小于 {d['max_wall_exclusive']:.4f} 秒，实测 {t['formal-d:0']['I11']['seconds']:.4f} 秒，尚需节约超过 {d['over_s']:.4f} 秒。单组只跑一次，无法把这段差额认定为稳定的硬件下限。

对原六候选，{len(speed)} 个配对池的交付顺序、距离矩阵、能量、属性和 E3 结果一致，逐文件核对了 {len(proof)} 对合理 CIF 的字节。速度增益来自执行变化。对固定快版的增益还包含六候选路由产生的数量差异。不能把对三提议的百分数都归于加速，也没有得到新的有效生成分布。
"""
 extra="""
## 方法解释与证据边界

检验了只要求标量能量的 P0 进程与需要导数的 B3 求解进程之间的计算差别。I11 按调用点保留同一份冻结模型的能量路径，检查输入字段、批大小、权重哈希与模型接口，适用域外回到原调用。另复用 Batch02 的 D4 启动方式。四臂比较可区分两个来源。固定共享快版、六候选和 MLE 在每块内打乱顺序，但候选臂在对照后运行。时间效应可能包含预热、缓存和主机负载，不能从四块数据宣称因果交互已被独立证实。

NequIP 已支持只输出能量，进程继承也是已有技术。本轮证明的是冻结特定管线中的执行效率与结果一致性，尚不能证明通用编译算法的原创性。这个结果适合写入系统优化实验，暂不把它单列为已通过第二创新点。未更改 W37、W40–42、W47 或前两批判定，未写 R3。

[方法图、公式与伪代码](I11/Method.md) · [逐组门槛](raw/formal-guard.csv) · [字节证据](raw/bytes.csv) · [独立确认](raw/confirm-verdict.json) · [原始停止](raw/formal-verdict.json) · [补齐日志](logs/diagnostic.log) · [消融和重抽样](Batch03_Factorial.md) · [交互核查](Batch03_Paired_Explorer.html)
"""
 put('Batch03_Final_Review','# 冻结能量模型的按需执行与启动复用\n\n'+summary+extra)
 with (B/'Batch03_GO_STOP_Decision.md').open('a') as f:f.write('\n## 正式判定及补齐诊断\n\n'+summary+'\n[归因与限制](Batch03_Final_Review.md)\n')
 if '--global-index' in sys.argv:
  dest=E/'innovation2-continuous/Innovation2_Continuous_Research_Report.md'
  with dest.open('a') as p:
   p.write('\n## 第三批独立与正式结果\n\n'+summary+'\n[方法、归因与局限](../innovation2-batch03/Batch03_Final_Review.md) · [交互核查](../innovation2-batch03/Batch03_Paired_Explorer.html)\n')
 print(summary)
if __name__=='__main__':run()
