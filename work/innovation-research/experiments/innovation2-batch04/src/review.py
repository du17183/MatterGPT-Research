from catalog import *
from collections import Counter
def run():
 t={k:r for k,r in read(A/'blocks.json').items() if all(m in r for m in ('I11','ancestor','fixed','six','mle'))}
 speed=read(A/'speedproof.json')['I11']
 speed=[q for q in speed if q['group']+':'+str(q['seed']) in t]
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
   report.append([g[-1].upper(),stamp(f),stamp(s),stamp(u),f'{vsfixed:+.2f}%',f'{same:+.2f}%',fmt(f),fmt(u),'、'.join(lines) or '过'])
  rows.append(dict(I11_vs_previous=gain(u,r['ancestor']),previous_rate=r['ancestor']['rate'],block=k,seed=rosters()[g]['seeds'][int(i)],fixed_R=f['rate'],six_R=s['rate'],I11_R=u['rate'],I11_vs_fixed=vsfixed,I11_vs_six=same,max_wall_exclusive=limit,over_s=lapse,quality_decreases_vs_fixed=' '.join(fails),fixed_quality=fmt(f),I11_quality=fmt(u),six_quality=fmt(s),diagnostic=False))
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
 phaseflags={}
 for stage in ('dev','confirm','formal'):
  v=A/f"{stage}-verdict.json"
  if not v.exists():continue
  h=read(v)
  if 'I11' not in h:continue
  m=check(t,stage,'I11')
  assert m['gates']==h['I11']['gates'] and m['go']==h['I11']['go']
  phaseflags[stage]=m['go']
 stages=[]
 for phase,label in [('dev','开发'),('confirm','独立确认'),('formal','已完成正式组，仅描述')]:
  u,s,f,c=[total(t,phase,n) for n in ('I11','six','fixed','mle')]
  if phase not in phaseflags and (phase!='formal' or not u):continue
  prior=total(t,phase,'ancestor')
  stages.append([label,stamp(f),stamp(s),stamp(c),stamp(prior),stamp(u),f'{gain(u,f):+.2f}%',f'{gain(u,s):+.2f}%',f'{gain(u,prior):+.2f}%',fmt(u)])

 formalrows=[m for m in rows if m['block'].startswith('formal')]
 ns=sum(v['I11_vs_fixed']>10 for v in formalrows)
 npass=sum(v['I11_vs_fixed']>10 and not v['quality_decreases_vs_fixed'] for v in formalrows)
 guard=sum(not v['quality_decreases_vs_fixed'] for v in formalrows)
 perf=table('阶段|固定快版|原六候选|读出 MLE|前批|I11|对固定|对六|对前批|I11 质量',stages)
 detail=table('组|固定快版|原六候选|I11|对固定|对六|固定质量|I11 质量|未过项',report)
 names_zh={'dev':'开发','confirm':'独立确认','formal':'正式'}
 state='，'.join(names_zh[g]+(' GO' if phaseflags[g] else ' STOP') for g in phaseflags) or '待完成'
 fails=[]
 for m in formalrows:
  if m['I11_vs_fixed']<=10:
   fails.append(f"* {m['block']} 在原交付量下要求全程严格小于 {m['max_wall_exclusive']:.4f} 秒，仍须减少超过 {m['over_s']:.4f} 秒。")
  if m['quality_decreases_vs_fixed']:
   fails.append(f"* {m['block']} 与固定快版相比下降的指标为 {m['quality_decreases_vs_fixed']}。即使把耗时降到零，保持当前候选和结果的纯加速也无法填平该差异。")
 n=len(formalrows)
 comp=('正式六组未启动。' if not n else f'已完成 {n} 组，其中 {ns} 组吞吐超过固定共享快版 10%，{guard} 组质量护栏全部通过，{npass} 组同时达标。')
 desc=('全部预注册系统门槛通过，支持把该方法列为计算系统方向的候选贡献。' if phaseflags.get('formal') else '尚未满足全部正式门槛，不能作为已验收的第二创新点。')
 blocked=read(A/'timeout.json')
 extra_rows=[]
 for label,remove in [('B 至 F 的完整观测',False),('除去异常 B 后的敏感性分析',True)]:
  subset={k:r for k,r in t.items() if k.startswith('formal-') and not(remove and k.startswith('formal-b'))}
  if not subset:continue
  u,s,f,c=[total(subset,'formal',n) for n in ('I11','six','fixed','ancestor')]
  extra_rows.append([label,len(subset),stamp(u),f'{gain(u,s):+.2f}%',f'{gain(u,c):+.2f}%',f'{gain(u,f):+.2f}%'])
 sensitivity=table('子集|组数|I11|对六|对前批|对固定',extra_rows)
 state+='，正式 A 组 BLOCKED'+('，其他面板已有明确失败，方法 STOP' if fails else '，完整验收未通过')
 if n:
  report.insert(0,['A','未运行','180 秒超时','未运行','UNKNOWN','UNKNOWN','UNKNOWN','UNKNOWN','BLOCKED'])
  detail=table('组|固定快版|原六候选|I11|对固定|对六|固定质量|I11 质量|未过项',report)
 summary=f"""**Batch04-I11 {state}。** {comp}{desc}

A 组的原六候选先执行，按注册在 180 秒超时，返回 124。已发布 24 个槽，23 个有终态，7 个组成有交付回执。JVASP-112516-1 留有弛豫前结构，无结束回执。几何进程中一个工作者的常驻内存最高采样为 {blocked['peak_sampled_gib']:.2f} GiB，CPU 接近单核 100%。尚不能区分弛豫内部算法、异常几何和软件实现的具体作用，根因 UNKNOWN。超时后释放对应工作进程，不替换 A、不增加槽、不重试。A 缺少同预算基准输出，不能进行规定的精确核对，因此 A 其余臂没有启动。没有给未运行臂判零或默认与基准同样超时。

方案列依次为合理唯一 CIF 数、冷启动至末次 D4 交付的总秒数、每分钟交付数。质量列依次为合理数、形成能命中、带隙命中、去重联合命中，前三项按固定槽数计。六候选每组成只送三个 B3 槽。固定共享快版按历史配置生成三条、三个槽。各阶段分离，未按测试集选参。前批表示在本批新面板运行的 Batch03-I11。相对前批的一列衡量新增机制的实际增量。

{perf}
{detail if n else ''}
## B 组异常计时与敏感性分析

B 组原六候选的几何进程从启动至就绪约 64.06 秒，完整交付 72.03 秒。同一时期有进程等待文件页，无法仅凭观察将额外时间全部归因于 A 的内存压力。保留实测值，另报去掉整个 B 组配对的事后敏感性分析。该子集只描述异常对合计的影响，不能用于筛选或改变验收规则。第三批 I11 及固定共享快版计时对照分列。缺少 A 组，六组总吞吐为 UNKNOWN。

{sensitivity}
{chr(10).join(fails)}

逐文件核对 {len(proof)} 对合理 CIF 的字节，核对 {len(speed)} 个配对池的 P0、ALIGNN、E3、距离矩阵及 D4 顺序。I11 与原六候选一致。正式对照还包含候选池变化，因此以对六候选的结果表示同预算速度收益。完整证据只适用于本机、原 9301 checkpoint 和本次封存的组成。相同组只在开发和独立阶段各有两条随机带，正式面板按组使用互异的一条。不能由合并吞吐推出每组达标。
"""
 extra="""
## 资源边界

[弛豫前几何快照](raw/a-pre-geometry.json)中同一组成的三个候选均为 20 个原子，最短周期原子间距约为 0.660、0.439 和 0.538 Å。中间一例没有返回。本次只有一个超时案例，距离仅供定位，没有据此排除样本或把距离当作因果解释。A 已占用原六候选 24 个槽，未增加重构次数。[三份原始权重](logs/weight-verification.log)和 [R2 四份文件](logs/thesis-r2.log)与恢复清单一致。

## 实验解释

单独启用时，延迟导入在原六候选路径执行，同时保持原始能量及 D4 启动。联合时在第三批的 P0 能量路径、D4 共享进程基础上应用跨进程依赖分析。三套进程均保留测量期内全部初始化。用当前开发数据做四臂消融，后两阶段重复最重要的增量对照，避免把前批收益计为新机制贡献。各块先运行原六候选，便于立即作结果核对。其余各臂使用预注册顺序随机化，六候选总是先运行仍可能引入文件页缓存和顺序偏差。固定快版与前批对照不固定在首位。

第一到第三批方法的终止结论不变。计算效率证据并未证明模型生成质量改善。普通延迟导入、使用只返回能量的路径和进程继承均为已知方法。要作为论文章节，应聚焦于跨阶段的依赖分析、适用域、强对照、可复核的增量以及输出一致性。当前实现预先审查了部分导入调用点，未形成可处理任意第三方模型的通用编译器。只在本机一套软件版本上验证，跨版本兼容性及其他模型权重泛化均为 UNKNOWN。未写 R3。

[算法框架与伪代码](I11/Method.md) · [独立与逐组验收](raw/formal-guard.csv) · [字节证据](raw/bytes.csv) · [A 组超时](raw/timeout.json) · [内存与状态](logs/formal-a-watch.log) · [开发和独立顺序](logs/series.log) · [其他面板顺序](logs/formal-other.log) · [四臂与置信区间](Batch04_Factorial.md) · [各阶段统计](raw/phase.csv) · [切换参照核对](Batch04_Paired_Explorer.html)
"""
 put('Batch04_Final_Review','# 多进程按需加载与精确执行\n\n'+summary+extra)
 with (B/'Batch04_GO_STOP_Decision.md').open('a') as f:f.write('\n## 额外强对照与质量核查\n\n'+summary+'\n[归因与限制](Batch04_Final_Review.md)\n')
 if '--global-index' in sys.argv:
  dest=E/'innovation2-continuous/Innovation2_Continuous_Research_Report.md'
  with dest.open('a') as f:
   f.write('\n## 第四批\n\n'+summary+'\n[机制与局限](../innovation2-batch04/Batch04_Final_Review.md) · [交互面板](../innovation2-batch04/Batch04_Paired_Explorer.html) · [分离增量](../innovation2-batch04/Batch04_Factorial.md)\n')
 print(state,n,ns,guard,npass)
if __name__=='__main__':run()
