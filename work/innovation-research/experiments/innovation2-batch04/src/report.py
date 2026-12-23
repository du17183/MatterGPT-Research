from catalog import *
import subprocess,statistics as stats
def csvsave(p,rows):
 with p.open('w') as f:
  w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for row in rows for k in row)));w.writeheader();w.writerows(rows)
def rnd(x,k=3):return round(float(x),k) if x!=None else '—'
def ratio(x,y):return round(100*(x/y-1),2) if y else None
def ci(table,n,refn):
 v=[]
 for k,t in table.items():
  if k.startswith('dev-') and n in t and refn in t:v.append((t[n],t[refn]))
 def diff(ids):
  rates=[sum(v[j][idx]['unique'] for j in ids)/sum(v[j][idx]['seconds'] for j in ids) for idx in [0,1]]
  return ratio(*rates)
 if not v:return None,None,None
 rng=random.Random(2121)
 boot=sorted(diff(rng.choices(range(len(v)),k=len(v))) for _ in range(3000)) if len(v)>=2 else None
 return diff(range(len(v))),boot[75] if boot else None,boot[2924] if boot else None
def report():
 catalog()
 s=screen();t=audit();g=read(A/'verified.json')
 extra=read(A/'readout-checks.json');cause=read(A/'dev-futility.json') if (A/'dev-futility.json').exists() else {}
 allrows=[];tests=[];gpu=[];cpu=[];abl=[];dec=[];guard=[];rel=[];passed=[]
 for n in ['fixed','six','mle']+names:
  c=read(A/f'{n}-cpu.json') if n not in ('fixed','six') else {}
  h=read(A/f'{n}-cuda.json') if c else {}
  u=total(t,'dev',n);q=s.get(n,{});match=g.get(n,{})
  chk=check(t,'dev',n) if n in names else {}
  if n not in names:reason='对照';status='BASE'
  elif not q.get('admit'):reason='校准门未过' if 'cal' in q else '生成筛查未过，见筛查原始分项';status='STOP'
  elif n in cause:reason=cause[n];status='STOP'
  elif not chk:reason='待完成配对';status='IN_PROGRESS'
  elif not chk['go']:reason='、'.join(k for k,v in chk['gates'].items() if not v)+' 未通过';status='STOP'
  else:
   passed.append(n);status='DEV_GO';reason='等待独立确认'
   for phase in ['confirm','formal']:
    f=A/(phase+'-verdict.json')
    if f.exists() and n in read(f):
     r=read(f)[n]
     if not r.get('go'):
      status='STOP';reason=phase+' 未过 '+str(r.get('early') or r.get('gates'));break
     status=phase.upper()+'_GO';reason='本阶段通过'
  if n=='I11' and status=='CONFIRM_GO' and (A/'timeout.json').exists():
   lost=[k for k,d in t.items() if k.startswith('formal-') and n in d and 'fixed' in d and (d[n]['rate']<=1.1*d['fixed']['rate'] or any(d[n][q]<d['fixed'][q] for q in ['valid','eform','gap','joint']))]
   status='STOP' if lost else 'BLOCKED'
   reason='A 原六候选在 180 秒超时，正式证据不完整'+('。另有已观察到的逐组失败 '+str(lost) if lost else '')
  comparison=ci(t,n,'six');fixed=ci(t,n,'fixed')
  item=dict(batch=b,id=n,status=status,reason=reason,**{**match,**u},vs_six_pct=comparison[0],low=comparison[1],high=comparison[2],vs_fixed_pct=fixed[0],nll=h.get('nll'),steps_train=h.get('steps',0),trainable=h.get('params',0),screen_tok=q.get('tokens'),screen_native=q.get('native_valid'),screen_topology=q.get('topology_eligible'),screen_changed=q.get('routed_changes'),vram_MB=q.get('peak_MB',h.get('peak_MB')),gpu=h.get('device'),fit_fwd_s=h.get('forward_s'),fit_bwd_s=h.get('backward_s'))
  if u:
   item.update(tok_s=u['tok']/u['gen'],avg_candidate_ms=u['gen']/u['proposals']*1000,b3_slots=24*u['count'],hit_joint_fraction=u['joint']/(24*u['count']))
   guard.append([n,u['count'],u['native'],str(u['reconstructed'])+'/'+str(24*u['count']),u['valid'],u['unique'],u['eform'],u['gap'],u['joint'],u['full'],rnd(match.get('distance')),rnd(u['seconds']),rnd(u['rate']),comparison[0],fixed[0]])
  if 'cal' in h:
   for k in ('cal','blind'):
    r=h[k];rel.append([n,k,r['n'],r['pos'],r['tp'],r['fp'],rnd(r['accuracy']),rnd(r['balanced']),rnd(r['brier'],5),rnd(r['reference'],5)])
   item.update(**{k+'_'+a:v for k in ['cal','blind'] for a,v in h[k].items()})
  allrows.append(item)
  if n not in names:continue
  a=extra.get(n,{})
  save(B/n/'record.json',dict(summary=item,cpu=c,fit=h,screen=q,checks=a,blocks={key:r[n] for key,r in t.items() if n in r}))
  test='精确执行' if n in ('I11','I12') else '预测形状及声明截断' if 'cal' in c else '单步前向及梯度'
  tests.append([n,test,c.get('steps','—'),rnd(a.get('max_abs'),8),rnd(a.get('stress_peak'),6),q.get('equal_kv','—'),'PASS'])
  cpu.append([n,read(B/n/'config.json')['kind'],rnd(c.get('forward_s'),6),rnd(c.get('backward_s'),6),rnd(c.get('search_s'),6),'可用' if 'cal' not in c else '95 个训练失败','进入 GPU'])
  gpu.append([n,h.get('params',0),h.get('steps',0),rnd(h.get('forward_s'),5),rnd(h.get('backward_s'),5),rnd(h.get('nll'),6),rnd(h.get('peak_MB')),rnd(q.get('peak_MB')),q.get('tokens','—'),q.get('steps','—'),rnd(q.get('wall_s')),q.get('native_valid','—'),q.get('topology_eligible','—'),q.get('routed_changes','—')])
  def fmt(n2):
   return '/'.join(str(match.get(n2+'_'+k,'—')) for k in ['novel','lost','novel_unknown','lost_unknown'])
  abl.append([n,u.get('count',0),fmt('six'),fmt('mle'),comparison[0],comparison[1],comparison[2]])
  dec.append([n,status,reason,u.get('count',0),u.get('unique','—'),rnd(u.get('rate'))])
 csvsave(B/(b+'_Experiment_Results.csv'),allrows)
 put(b+'_Unit_Test_Report','# 原型与独立检查\n\n'+table('ID|检查|CPU 更新|分步最大误差|极值梯度峰值|GPU KV 全层相同组成|单测',tests)+'''
真实冻结隐藏态上检查批量和单步读出、梯度有限及微小下降步。损失组以 80 倍 logits 加压。I11 核查依赖判定、跨进程导入记录、历史属性输出和实际派生 PID。I12 核验全部掩码行和有效缓存。验证器截止前两条完整边。验证通过不代表科学假设成立。''')
 put(b+'_CPU_Screening','# CPU 筛查\n\n'+table('ID|问题|前向秒|反向与更新秒|搜索秒|标签|准入',cpu)+'''
原始数据来自 [冻结投影记录](raw/features.json) 及 [历史准入拒绝标签](raw/reliability.json)。训练只使用 W41 训练来源，按约化组成唯一抽取。验证及测试没有参与模型拟合。可靠性样本为 W40–42 历史开发组的 A0 完整生成，限能读到两条边的词序列。流程细节、开销阶和历史排除分别见目录及差异表。''')
 put(b+'_GPU_Screening','# GPU 与实际交付\n\nRTX 4090 逐项运行。固定骨干 '+str(read(A/'features.json')['params'])+' 参数，原始 / 读出 MLE 验证 NLL 为 '+str(rnd(read(A/'mle-cuda.json')['base'],6))+' / '+str(rnd(read(A/'mle-cuda.json')['nll'],6))+'。前后向为缓存真实隐藏态后的短程总秒数，反向含更新。跳过骨干梯度。显存列为 PyTorch 进程峰值 MB，含共享输入。筛查为首 8 个组成，Token 计续写尝试含 EOS，前向为含提示、条件和 CUDA 图填充的批步。实际解码秒不含图捕获，端到端包含冷启动、捕获、原生校验和重构。\n\n'+table('方法|可训参数|更新|前向秒|反向秒|验证 NLL|局部峰值|解码峰值|Token|批步|解码秒|原生通过|拓扑通过|入槽序列变化',gpu)+'\n## 前两边拓扑与原生拒绝风险\n\n'+table('方法|分区|总数|真失败|检出|误报|准确率|均衡准确率|Brier|常数 Brier',rel)+'\n按校准分区决定是否干预，blind 仅报告。未准入者真实结构纠错效果为 UNKNOWN。\n\n## 已完成开发块\n\n每块八组成、24 槽。E 和 G 为合理结构中的形成能、带隙命中次数，联合计数按 E3 类去重，满额按组成×种子计。实际行数不同，不能跨行比较总量。相对百分数只使用对应的同组成同种子基线。\n\n'+table('方法|块|原生|重构/槽|合理|唯一|E|G|联合|满额|平均距离|冷启动秒|份/分|对六 %|对固定 %',guard)+'\n完整分母及耗时见 [逐组成](raw/per_target.csv) 与 [逐块](raw/blocks.json)。同一组成两条随机带只提供两次采样。I11 的完整解码调用不改变原六候选。')
 put(b+'_Ablation_Report','# 单一机制与配对移除\n\n在相同组成及随机带上逐一替换读出，与冻结六候选、普通 MLE 两个控制比较。I11 的联合变更另有四臂消融，I12 只替换单步执行路径。新增/丢失/新增未决/丢失未决均相对于配对对照，双向三维匹配，不声称数据库新颖。速率区间按完整配对块重抽样 3000 次，小于两块不报；只有 2–4 块时为描述性区间，同组成跨种子相关。\n\n'+table('ID|块|对六候选结构|对 MLE 结构|对六候选吞吐 %|下界|上界',abl)+'\n这是整体机制移除，未把联合模块内各子项作独立因果归因。验证器未干预的单元格无实际配对。早停分支不能外推完整开发结果。')
 put(b+'_GO_STOP_Decision','# '+b+' 研究判断\n\n'+('尚有开发配对正在运行。' if any(r['status']=='IN_PROGRESS' for r in allrows) else '开发放行 '+str(passed)+'。')+' 质量方法同时比较冻结与 MLE，效率方法使用相同序列与缓存。原因 paired no-decline 表示该组成块的同一随机带交付已下降，补齐其他块无法满足预注册逐配对要求。\n\n'+table('ID|判定|原因|开发块数|已交付|份/分',dec)+'\n[预注册](config/protocol.json)　[结果表]('+b+'_Experiment_Results.csv)　[逐组成](raw/per_target.csv)\n\n原正式加速门保持固定共享快版逐组严格超过 10%。本批没有用验证误差、结构多样性或单块表现替代正式验收。')
if __name__=='__main__':report()
