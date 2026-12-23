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
 assert sum(' starts' in line for p in [dir/'logs/series.log',dir/'logs/diagnostic.log'] if p.exists() for line in p.read_text().splitlines())<=panels
 counts=collections.Counter(i['status'] for i in methods)
 cold=sum(bool(i['count']) for i in methods)
 return dict(batch=protocols['batch'],methods=20,cpu=20,cuda=20,entered_b3=cold,blocks=panels,proposals=gen,slots=slots,stop=counts['STOP'],dev_go=sum(bool(v.get('go')) for v in read(dir/'raw/dev-verdict.json').values()),confirm_go=sum(bool(v.get('go')) for v in read(dir/'raw/confirm-verdict.json').values()) if (dir/'raw/confirm-verdict.json').exists() else 0,formal_go=counts.get('FORMAL_GO',0),commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=dir,text=True).strip())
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
  f.write('\n## 运行回执审计\n\n'+table('批次|实现|CPU|4090|进入重构的方法|冷启动块|块内提议|槽|STOP|开发过|确认过|正式过',vals))
  f.write(f"""
逐批检查到 {len(seen)} 个封存的不同约化组成，含未启封的预留名单。这个数字不作为已运行样本数。每块八个组成，每组成三个重构请求位，表中计入对照与消融，不把跳过或失败的槽当作实际成功。重复随机带和多方法共享组成均按运行次数计。筛查阶段的生成未合并到在线候选预算。各阶段通过数是累计经过该阶段的方案数，终态以每个方法的最终一行判定为准。

训练仅更新附加模块或读出。短程训练未通过说明该设置下未取得足够证据。历史样本被重新编码，未经认证为预训练原 Token。校准不合格的预测器未进入实际干预，其结构变化为 UNKNOWN。各批学习过程记录在原始目录，汇总表中的独立候选行使用开发数据，有些方法按协议仅完成部分配对，独立和正式成绩见分批报告。前两批未通过开发，第三批仅四组速度达标。每批出现过的历史方法均按原结论保留，W37 也没有重复计数。

[逐批审计与 Git 版本](Innovation2_Audit.csv) · [第一到三十九轮记录](../innovation2-batch01/Historical_Innovation_Index.md) · [历史禁重复清单](../innovation2-batch01/Rejected_Directions.md) · [复用资产](../innovation2-batch01/Reusable_Code_Assets.md) · [基线定义](../innovation2-batch01/Existing_Baselines.md) · [第三批审计](../innovation2-batch03/Batch03_Final_Review.md)

所有运行依赖当前工作区内原项目以及已有 CPU、GPU 和 ALIGNN 环境。归档保留符号链接与原始文件位置，未将原冻结权重复制进压缩包。
""")
 print(vals)
if __name__=='__main__':append()
