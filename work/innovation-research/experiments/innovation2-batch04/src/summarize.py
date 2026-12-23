from catalog import *
from collections import Counter
def evaluate():
 t=read(A/'blocks.json')
 rows=[]
 for k,r in t.items():
  g,ss=k.split(':')
  for name,arm in r.items():
   p=root(g,ss,name);runtime=read(p/'runtime.json');start=runtime['start']
   last_draw=max(read(f)['end'] for f in p.glob('pool_*/draw-*.runtime.json'))
   end=max(read(f)['pools'][0]['delivered'] for f in p.glob('pool_*/pipeline_result.json'))
   assert abs(arm['seconds']-end+start)<1e-4
   geo=read(p/'resident_workers/shared/ready.json')
   a=read(p/'resident_workers/shared/deferred.json') if (p/'resident_workers/shared/deferred.json').exists() else None
   out=dict(key=k,arm=name,wall_s=end-start,geo_ready_s=geo['ready']-start,geo_init_s=geo['ready']-geo['start'],matplotlib_after=a['loaded'] if a else None,last_draw_s=last_draw-start,tail_s=end-last_draw,unique=arm['unique'],rate=arm['rate'])
   for j in ('p0','alignn'):
    files=[read(f)[j] for f in p.glob('pool_*/evaluation_runtime.json') if j in read(f)]
    proc=p/(j+'-resident')/'worker-1'
    trace=read(proc/'deferred.json') if (proc/'deferred.json').exists() else None
    if name in ('I11','energy'):assert trace and trace['trace'] and a
    out[j+'_launch']=read(proc/'launch.json')['time']-start
    out[j+'_first']=min(e['first_proxy_started'] for e in files if e.get('first_proxy_started'))-start
    out[j+'_last']=max(e['last_proxy_finished'] for e in files if e.get('last_proxy_finished'))-start
    out[j+'_loaded_plt']=trace['plt'] if trace else None
   rows.append(out)
 with (A/'critical.csv').open('w') as f:
  w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
 stage=[];effects=[]
 for phase in ('dev','confirm','formal'):
  for n in ('fixed','six','mle','ancestor','energy','I11','I12'):
   a=total(t,phase,n)
   if not a:continue
   blocks={k for k in t if k.startswith(phase+'-') and n in t[k]}
   paired={k:t[k] for k in blocks}
   pct=lambda m: round(100*(a['rate']/total(paired,phase,m)['rate']-1),4) if all(m in v for v in paired.values()) else ''
   stage.append(dict(phase=phase,arm=n,slots=a['count']*24,vs_fixed=pct('fixed'),vs_six=pct('six'),vs_previous=pct('ancestor'),**a))
   series=[q for q in rows if q['key'] in blocks and q['arm']==n]
   med=lambda col: round(st.median(q[col] for q in series),3)
   effects.append([phase,n,len(blocks),*[med(h) for h in ['geo_ready_s','last_draw_s','p0_last','alignn_last','tail_s','wall_s']]])
 with (A/'phase.csv').open('w') as f:
  w=csv.DictWriter(f,fieldnames=stage[0]);w.writeheader();w.writerows(stage)
 with (B/'Batch04_Factorial.md').open('a') as f:
  f.write('\n## 关键阶段中位秒数\n\n从每次冷启动分别计时。尾部表示最后一个重构请求结束至最后一次 D4 交付，含排队。各列独立取中位数，不可直接相加。ancestor 为上一批 I11，energy 为仅延迟导入。\n\n'+table('阶段|方法|块|几何就绪|最后重构|最后 P0|最后 ALIGNN|尾部|全程',effects)+'\n[逐块时间线](raw/critical.csv) · [逐阶段原始统计](raw/phase.csv)\n')
 print(len(rows),'runs',len(stage),'cells')
if __name__=='__main__':evaluate()
