from assess import *
def totalq(t,k):return round(60*sum(p[k]['unique'] for p in t)/sum(p[k]['seconds'] for p in t),3)
def append():
 rows=read(A/'blocks.json')
 q=read(A/'speedproof.json')
 table=[];status=[];ledger=[];raw=[];viz=[];phases=[]
 def num(x):return f"{x:.3f}"
 for section in ('dev','confirm','formal'):
  group=[(k,t) for k,t in rows.items() if k.startswith(section+'-') and 'I11' in t]
  if not group:continue
  r=[t for _,t in group]
  for k,t in group:
   st=t['six'];u=t['I11'];f=t['fixed']
   line=[k,st['unique'],f['unique'],u['unique'],num(st['seconds']),num(f['seconds']),num(u['seconds']),num(u['rate']),num(100*(u['rate']/st['rate']-1)),num(100*(u['rate']/f['rate']-1))]
   status.append(line)
  phases.append([section,len(group),sum(u['I11']['unique'] for u in r),totalq(r,'I11'),totalq(r,'six'),totalq(r,'fixed'),num(100*(totalq(r,'I11')/totalq(r,'six')-1)),num(100*(totalq(r,'I11')/totalq(r,'fixed')-1))])
 def tab(head,body):
  return '|'+head+'|\n|'+'---|'*(head.count('|')+1)+'\n'+''.join('|'+ '|'.join(map(str,a))+'|\n' for a in body)
 for k,t in rows.items():
  if not k.startswith('dev-') or not all(n in t for n in ('six','ancestor','energy','I11')):continue
  cells=[t[n]['seconds'] for n in ('six','ancestor','energy','I11')]
  a,c,d,e=cells
  assert len({t[n]['unique'] for n in ('six','ancestor','energy','I11')})==1
  g,i=k.split(':')
  vals=[]
  for n in ('six','ancestor','energy','I11'):
   h=root(g,i,n);times=[json.loads(x)['wall_s'] for f in h.glob('pool_*/evaluation/work/p0/predictions.jsonl') for x in f.read_text().splitlines()]
   ledger.append(dict(block=k,method=n,n=len(times),service_s=sum(times),seconds=t[n]['seconds'],unique=t[n]['unique'],b3_sum=t[n]['b3'],rate=t[n]['rate']))
   vals.append(sum(times))
  raw.append([a,c,d,e,a-d,c-e,a-c,d-e,d+c-a-e])
  table.append([k]+list(map(num,raw[-1])))
  viz.append([k]+list(map(num,vals)))
 if raw:table.append(['块均值']+[num(sum(v)/len(v)) for v in zip(*raw)])
 if ledger:
  with (A/'factorial.csv').open('w') as f:
   w=csv.DictWriter(f,fieldnames=list(ledger[0]));w.writeheader();w.writerows(ledger)
 text="""# 两因素配对消融

保持冻结的六候选生成、固定三个重构槽、P0 目标、模型权重和属性校正。A 为原执行，B 只复用 D4，C 只对 P0 执行能量子图，D 为联合。下表以秒计，差为正表示节约。交互按 (B−D)−(A−C) 计算，表示开启 D4 复用后裁剪求导多节约的时间。单次差异受运行顺序和 CPU 争用影响。

"""+tab('块|A|B|C|D|A−C|B−D|A−B|C−D|交互',table)+'\n## P0 服务耗时之和\n\n服务秒不含排队和装载，不能与冷启动节约相加。\n\n'+tab('块|A|B|C|D',viz)+'\n## 全量重放核对\n\n'
 for n,x in q.items():
  eq=sum(a['rows_equal'] and a['distance'] and a['order'] for a in x)
  text+=f"* {n} 有 {eq}/{len(x)} 个池的 CIF 摘要、E3 类、距离、P0、形成能和带隙及 D4 顺序一致。\n"
 text+='\n[历史能量逐条核对](raw/energy-audit.json) · [各因子服务时间](raw/factorial.csv) · [实际结构核对](raw/speedproof.json)\n\n'
 text+='[NequIP 官方文档](https://nequip.readthedocs.io/en/latest/guide/configuration/model.html)已有 do_derivatives=false。本机 nequip/nn/grad_output.py 也支持能量路径。本实验处理已编译的冻结 TorchScript，并在两种启动组织下核对数值与时间。不把去掉求导或复用进程单独主张为学术首创。\n'
 (B/'Batch03_Factorial.md').write_text(text)
 with (B/'Batch03_Ablation_Report.md').open('a') as f:f.write('\n[完整四臂分析](Batch03_Factorial.md)\n')
 with (B/'Batch03_GO_STOP_Decision.md').open('a') as f:f.write('\n## I11 全部实测面板\n\n'+tab('阶段|块|交付|联合份/分|六份/分|固定份/分|对六 %|对固定 %',phases)+'\n'+tab('块|六份|固定份|联合份|六秒|固定秒|联合秒|联合份/分|对六 %|对固定 %',status)+'\n[四臂与新颖性边界](Batch03_Factorial.md)\n')
if __name__=='__main__':append()
