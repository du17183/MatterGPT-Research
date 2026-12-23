from assess import *
from collections import defaultdict
def estimate(group,n='six'):
 rows=defaultdict(list)
 for k,t in group:rows[k.split(':')[0]].append(t)
 def pct(keys):
  z=[item for key in keys for item in rows[key]]
  def rate(m):return sum(t[m]['unique'] for t in z)/sum(t[m]['seconds'] for t in z)
  return 100*(rate('I11')/rate(n)-1.)
 keys=list(rows);rng=random.Random(39121)
 sample=sorted(pct(rng.choices(keys,k=len(keys))) for i in range(5000))
 return [len(keys),round(pct(keys),3),round(sample[125],3),round(sample[4874],3)]
def main():
 t=read(A/'blocks.json');out=[]
 for phase in ['dev','confirm','formal']:
  g=[(k,v) for k,v in t.items() if k.startswith(phase+'-') and 'I11' in v]
  if not g:continue
  for n in ['six','fixed']:
   out.append([phase,n,*estimate(g,n)])
 save(A/'cluster.json',out)
 txt='''\n## 按组成面板保留配对\n\n以八组成面板为重抽样单位，同一面板的两套随机带一起抽取。每次合计交付数和时间再求比值。5000 次重抽样的百分位区间只描述当前面板，开发和独立阶段各仅两个面板，区间不能证明总体显著性。\n\n|阶段|参照|不同面板|联合吞吐变化 %|2.5%|97.5%|\n|---|---|---|---|---|---|\n'''
 txt+=''.join('|'+'|'.join(map(str,v))+'|\n' for v in out)
 if (A/'p0-paired.json').exists():
  c=read(A/'p0-paired.json')
  txt+='\n## 历史结构上的同核 CPU 归因\n\n对 Batch02 的 93 条结构逐条随机排列三种调用，同一 CPU 核、同一计算器，调用前重置 ASE 结果缓存。direct 仅作机制诊断，直接取同一权重的内部能量模型。它没有部署端适用域判定，不能直接替代原生接口。各臂计时不含权重装载，也不能替代系统结果。\n\n|调用|能量逐位相同|服务秒合计|单次中位毫秒|\n|---|---|---|---|\n'
  for n,d in c['results'].items():txt+=f"|{n}|{d['same']}/{d['n']}|{d['total_s']:.4f}|{d['median_s']*1000:.3f}|\n"
  txt+='\n[同核 CPU 明细](raw/p0-paired.json)\n'
 with (B/'Batch03_Factorial.md').open('a') as f:f.write(txt)
 print(out)
if __name__=='__main__':main()
