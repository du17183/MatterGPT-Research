from catalog import *
from pathlib import Path
from collections import Counter
F=E/'innovation2-continuous';F.mkdir(exist_ok=True)
def write(name,body):(F/(name+'.md')).write_text(body.strip()+'\n')
def main():
 blocks=[];papers=[];results=[];made=[];rejected=[]
 for x in sorted(E.glob('innovation2-batch[0-9][0-9]')):
  name='Batch'+x.name[-2:]
  csvp=x/(name+'_Experiment_Results.csv')
  if not csvp.exists():continue
  prefix='../'+x.name+'/'
  vals=[v for v in csv.DictReader(csvp.open()) if v['id'].startswith('I')]
  counts=Counter(r['status'] for r in vals)
  blocks.append([f'[{name}]({prefix}{name}_GO_STOP_Decision.md)',len(vals),str(dict(counts)),f'[源码]({prefix}{name}_Implementation_Index.md)',f'[结果]({prefix}{name}_Experiment_Results.csv)',f'[校验]({prefix}{name}_SHA256SUMS)'])
  papers.append((x/'config/papers.md').read_text())
  titles={r[0]:r[1] for r in csv.reader((x/'config/ideas.tsv').open(),delimiter='\t')}
  for v in vals:
   n=v['id'];results.append(v)
   made.append([name+'-'+n,f'[{titles[n]}]({prefix}{n}/README.md)',v['status']])
   if v['status']=='STOP':rejected.append([name+'-'+n,titles[n],v['reason']])
 doc=table('批次|实现数|进展|代码|数据|清单',blocks)
 write('Innovation2_All_Batches_Index','# 分批进展\n\n'+doc)
 write('Innovation2_Paper_Library','\n\n'.join(papers))
 write('Innovation2_Rejected_Methods','# 停止记录\n\n'+table('编号|机制|停止原因',rejected))
 write('Innovation2_Implemented_Methods','# 实现索引\n\n'+table('编号|方法|判定',made))
 with (F/'Innovation2_Experiment_Results.csv').open('w') as f:
  w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for v in results for k in v)));w.writeheader();w.writerows(results)
 write('Innovation2_Continuous_Research_Report','# 材料逆向生成研究 · 创新点二\n\n'+doc+'\n\n[实验总表](Innovation2_Experiment_Results.csv) · [停止理由](Innovation2_Rejected_Methods.md) · [实现](Innovation2_Implemented_Methods.md) · [文献](Innovation2_Paper_Library.md)\n\n完整重构冷启动到最后一份 D4，每组成最多六候选、三个 B3 槽。历史固定快版保持三提议。仅开发信号不能替代独立确认和逐组六组正式验收。保留 C2 和原 B3，R3 暂缓。')
if __name__=='__main__':main()
