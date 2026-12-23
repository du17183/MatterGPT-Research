from assess import *
def append():
 r=read(A/'speedproof.json')
 txt=['\n## 两条精确加速路径核验','']
 for n,xx in r.items():
  eq=sum(t['order'] and t['rows_equal'] and t['distance'] for t in xx)
  txt.append(f"{n} 有 {eq}/{len(xx)} 个已交付池的入槽结构摘要、两路代理、距离以及 D4 顺序一致。最后完成的代理为 P0 的池数为 {sum(t['last_proxy']=='p0' for t in xx)}。")
 tt=list(csv.DictReader((A/'timing.csv').open()))
 txt.extend(['','|块|方法|选择器就绪秒|最后 B3 秒|尾段秒|全程秒|','|---|---|---|---|---|---|'])
 for q in tt:
  if q['run'].endswith(('six','I11')):txt.append('|'+q['run'][5:-4]+'|'+q['run'][-3:]+'|'+'|'.join(f'{float(q[k]):.3f}' for k in ['selector','last_B3','tail','wall'])+'|')
 txt.append('\n进程导入重叠的自耗时只是代价模型输入。I11 同时使选择器就绪提前并复用了部分依赖，没有额外的同一时点独立启动臂，不能把效果完全归因于共享。')
 with (B/'Batch02_Ablation_Report.md').open('a') as f:f.write('\n'.join(txt)+'\n')
if __name__=='__main__':append()
