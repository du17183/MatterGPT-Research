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
  g=[(k,v) for k,v in t.items() if k.startswith(phase+'-') and all(m in v for m in ('I11','ancestor','fixed','six','mle'))]
  if not g:continue
  for n in ['six','fixed','ancestor']:
   out.append([phase,n,*estimate(g,n)])
 save(A/'cluster.json',out)
 txt='''\n## 按组成面板保留配对\n\n以八组成面板为重抽样单位，同一面板的两套随机带一起抽取。每次合计交付数和时间再求比值。5000 次重抽样的百分位区间只描述当前面板，开发和独立阶段各仅两个面板，区间不能证明总体显著性。\n\n|阶段|参照|不同面板|联合吞吐变化 %|2.5%|97.5%|\n|---|---|---|---|---|---|\n'''
 txt+=''.join('|'+'|'.join(map(str,v))+'|\n' for v in out)
 with (B/'Batch04_Factorial.md').open('a') as f:f.write(txt)
 print(out)
if __name__=='__main__':main()
