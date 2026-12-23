"""Paired shifts of text, graph and deliveries, no counterfactual imputation."""
from pathlib import Path
from collections import Counter
from assess import B,E,read,save
import csv,sys
from c2check import Graph
def inspect_pairs(root):
 raw=root/'raw'
 choices=read(root/'config/selected.json')
 rows=[]
 for n in choices['full']+choices['diagnostic']:
  if root.name=='innovation2-batch09' and n=='I18':continue
  for panel,d in read(raw/'blocks.json').items():
   if not panel.startswith('dev-'):continue
   group,k=panel.split(':')
   def folder(label):return raw/('live-'+group+'-'+k+'-'+label)
   def words(label,i):
    v=read(folder(label)/f'pool_{i:03d}/queue.json')
    return [s['slices'] for s in v], [str(Graph.parse(s['slices']).quotient()) for s in v if s['native_parse']]
   validate=read(raw/'validation'/(folder(n).name+'.json'))
   for i,s in enumerate(validate):
    a,b=words('six',i);x,y=words(n,i)
    def u(z):
     p=folder(z)/f'pool_{i:03d}/pipeline_result.json'
     return read(p)['pools'][0]['selected_unique'] if p.is_file() else 0
    r=s['versus']['six'];novel=Counter(r['novel'].values());lost=Counter(r['lost'].values())
    rows.append(dict(arm=n,panel=panel,i=i,changed_positions=sum(j!=k for j,k in zip(a,x)),new_text=sum((Counter(x)-Counter(a)).values()),
       new_graph=len(set(y)-set(b)),lost_graph=len(set(b)-set(y)),new_structure=novel['NEW'],lost_structure=lost['NEW'],unknown=novel['UNKNOWN']+lost['UNKNOWN'],
       base=u('six'),candidate=u(n),delta=u(n)-u('six')))
 return rows
def main():
 out=[];md=['# 结构替换与交付增量','','相同组成和随机带内比较原六候选同底座。图列是相对该对照新增的合格入槽规范图集合元素数，按池相加。三维列直接取已执行的双向结构匹配。图键和三维匹配没有一一对应，不能解释为转化漏斗。只有同一行内部的差值是配对比较。','','|批次|方法|入槽文本位置改变|新增原生图|新增三维类|流失三维类|未决方向|交付上升/持平/下降池|净交付|','|---|---|---|---|---|---|---|---|---|']
 for root in [E/'innovation2-batch06',E/'innovation2-batch07',E/'innovation2-batch08',E/'innovation2-batch09',E/'innovation2-batch10',B]:
  rows=inspect_pairs(root)
  for n in sorted(set(r['arm'] for r in rows)):
   v=[r for r in rows if r['arm']==n]
   assert len(v)==32
   s=lambda k:sum(i[k] for i in v)
   counts=[sum((i['delta']>0)-(i['delta']<0)==v0 for i in v) for v0 in (1,0,-1)]
   md.append('|'+ '|'.join(map(str,[root.name[-2:],n,s('changed_positions'),s('new_graph'),s('new_structure'),s('lost_structure'),s('unknown'),'/'.join(map(str,counts)),s('delta')]))+'|')
  out.extend(dict(batch=root.name[-2:],**v) for v in rows)
 with (B/'raw/paired_flow.csv').open('w') as f:
  w=csv.DictWriter(f,fieldnames=out[0]);w.writeheader();w.writerows(out)
 (B/'Cross_Batch_Comparison.md').write_text('\n'.join(md)+'\n')
 print('\n'.join(md[-8:]))
if __name__=='__main__':main()
