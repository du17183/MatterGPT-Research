"""Independent manifest and summary. Reads each directory, never edits previous batches."""
from catalog import *
import subprocess,collections,math,os
from functools import reduce
def formula(s):
 els=[]
 for v in s.split():
  if v.isdigit():break
  els.append(v)
 z=collections.Counter(els)
 factor=reduce(math.gcd,z.values())
 return tuple(sorted((e,n//factor) for e,n in z.items()))
def count(dir):
 protocols=read(dir/'config/protocol.json')
 methods=[g for g in csv.DictReader((dir/(protocols['batch']+'_Experiment_Results.csv')).open()) if g['id'].startswith('I')]
 assert len(methods)==20
 for item in methods:
  n=item['id']
  for name in ('README.md','run.py','test.py','config.json','algorithm.py','record.json'):
   assert (dir/n/name).is_file(),(dir,n,name)
  assert read(dir/'raw'/f'{n}-cuda.json')['device'].endswith('4090')
  assert read(dir/'raw'/f'{n}-cpu.json')['device']=='CPU'
  assert read(dir/n/'record.json')['summary']['status']==item['status']
 blocks=read(dir/'raw/blocks.json')
 panels=sum(len(a) for a in blocks.values())
 receipts=list(dir.glob('raw/live-*/runtime.json'))
 assert len(receipts)==panels
 slots=0;gen=0;valid=0;unique=0
 for k,arms in blocks.items():
  g,i=k.split(':')
  for n,d in arms.items():
   assert d['proposals']==(24 if n=='fixed' else 48)
   root=dir/'raw'/f'live-{g}-{i}-{n}'
   slots+=24;gen+=d['proposals'];valid+=d['valid'];unique+=d['unique']
   assert len(list(root.glob('pool_*/draw-*.runtime.json')))==24
   assert len(list(root.glob('pool_*/evaluation_runtime.json')))==8
   for rec in root.glob('pool_*/evaluation_runtime.json'):
    assert (rec.parent/'pipeline_result.json').exists() or read(rec)['status']=='NO_RECONSTRUCTED_CIF'
 assert sum(' starts' in line for p in [dir/'logs/series.log',dir/'logs/diagnostic.log',dir/'logs/formal-other.log'] if p.exists() for line in p.read_text().splitlines())<=panels+int((dir/"raw/timeout.json").exists())
 counts=collections.Counter(i['status'] for i in methods)
 cold=sum(bool(i['count']) for i in methods)
 return dict(batch=protocols['batch'],methods=20,cpu=20,cuda=20,entered_b3=cold,blocks=panels,proposals=gen,slots=slots,stop=counts['STOP'],blocked=counts['BLOCKED'],dev_go=sum(bool(v.get('go')) for v in read(dir/'raw/dev-verdict.json').values()),confirm_go=sum(bool(v.get('go')) for v in read(dir/'raw/confirm-verdict.json').values()) if (dir/'raw/confirm-verdict.json').exists() else 0,formal_go=counts.get('FORMAL_GO',0),commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=dir,text=True).strip())
def check():
 dirs=[E/f'innovation2-batch{k:02d}' for k in range(1,int(b[-2:])+1)]
 seen=set();rows=[]
 for d in dirs:
  f=[]
  for name in sorted((d/'config').glob('roster-*.json')):
   for q in read(name):f.append(formula(q['raw']))
  assert len(f)==len(set(f))==80 and seen.isdisjoint(f), (d,len(set(f)),len(seen.intersection(f)))
  seen.update(f)
  rows.append(count(d))
 return rows,seen
def append():
 dest=E/'innovation2-continuous'
 rows,seen=check()
 F=dest/'Innovation2_Audit.csv'
 with F.open('w') as f:
  w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
 keys=list(rows[0])[:-1]
 vals=[[u[q] for q in keys] for u in rows]
 vals.append(['合计']+[sum(u[q] for u in rows) for q in keys[1:]])
 with (dest/'Innovation2_Continuous_Research_Report.md').open('a') as f:
  f.write('\n## 运行回执审计\n\n'+table('批次|实现|CPU|4090|进入重构的方法|冷启动块|块内提议|槽|STOP|受阻|开发过|确认过|正式过',vals))
  f.write(f"""
逐批检查到 {len(seen)} 个封存的不同约化组成，含未启封的预留名单。这个数字不作为已运行样本数。计数仅含完整回执，另有第四批正式 A 组已发布 48 提议、24 槽，其中 23 个槽有终态。每块八个组成，每组成三个重构请求位，表中计入对照与消融，不把跳过或失败的槽当作实际成功。重复随机带和多方法共享组成均按运行次数计。筛查阶段的生成未合并到在线候选预算。各阶段通过数是累计经过该阶段的方案数，终态以每个方法的最终一行判定为准。

训练仅更新附加模块或读出。短程训练未通过说明该设置下未取得足够证据。历史样本被重新编码，未经认证为预训练原 Token。校准不合格的预测器未进入实际干预，其结构变化为 UNKNOWN。各批学习过程记录在原始目录，汇总表中的独立候选行使用开发数据，有些方法按协议仅完成部分配对，独立和正式成绩见分批报告。前两批未通过开发，第三批仅四组速度达标。每批出现过的历史方法均按原结论保留，W37 也没有重复计数。

[逐批审计与 Git 版本](Innovation2_Audit.csv) · [第一到三十九轮记录](../innovation2-batch01/Historical_Innovation_Index.md) · [历史禁重复清单](../innovation2-batch01/Rejected_Directions.md) · [复用资产](../innovation2-batch01/Reusable_Code_Assets.md) · [基线定义](../innovation2-batch01/Existing_Baselines.md) · [第三批审计](../innovation2-batch03/Batch03_Final_Review.md)

所有运行依赖当前工作区内原项目以及已有 CPU、GPU 和 ALIGNN 环境。归档保留符号链接与原始文件位置，未将原冻结权重复制进压缩包。
""")
 print(vals)
if __name__=='__main__':append()
if __name__=='__main__':
 doc=E/'innovation2-continuous/Innovation2_Continuous_Research_Report.md'
 text=doc.read_text()
 t=read(A/'blocks.json')
 paired=[k for k,r in t.items() if 'I11' in r and 'ancestor' in r]
 better=sum(t[k]['I11']['rate']>t[k]['ancestor']['rate'] for k in paired)
 msg=f"""
**正式验收受阻，暂不定稿。** 第四批 I11 在原六候选交付一致的条件下通过开发和独立确认。独立阶段吞吐从 92.98 到 110.39 份/分。相对上一批 I11，新增机制的独立增量为 5.40%，在开发、独立和已完成正式组共 {better}/{len(paired)} 个配对块中更快。开发四臂显示，仅延迟导入平均节约 0.867 秒，在上一批方案上追加时节约 0.524 秒，两个机制节约的秒数有重叠。

B–F 逐组超过固定快版 10% 且质量达标。A 的原六候选对照在单块预算内没有完成，六组结论不能成立。B 的一次异常冷启动不能作为典型加速证据。没有以新组成替代失败面板，也没有把已公开正式样本退回训练。原有六组门槛不变。通用延迟加载、能量模式和进程复用均有既有工作，建议保留“面向材料逆向生成的多进程按需加载与精确推理”作为系统研究候选，学术独立性仍需对自动依赖选择、普通延迟加载和跨环境泛化作出论证。未自动启动第五批。当前已通过独立确认，剩余障碍是本轮固定对照的实际资源上限。更换算法名称或更换失败样本无法补齐本次验收。

下一个有依据的动作是只针对冻结重构的内存增长做隔离归因，先确认弛豫对邻域大小及中间张量的需求。若要重跑，须重新预注册双方一致的资源保护、超时记账和全新盲测，不追加本次耗尽的 B3 槽。未执行该复跑，未撰写 R3。

"""
 doc.write_text(text.replace('\n\n','\n'+msg,1))
