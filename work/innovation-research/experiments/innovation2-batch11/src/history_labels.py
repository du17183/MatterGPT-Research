"""Separate history of labelled interventions. No confirm/formal items or test examples used."""
from pathlib import Path
from collections import Counter,defaultdict
import csv,json
B=Path(__file__).resolve().parents[1];E=B.parent
L=[]
def read(p):return json.loads(p.read_bytes())
def push(source,target,arm,tape,base,new):
 L.append(dict(source=source,target=target,arm=arm,tape=tape,base=base,new=new,gain=new-base))
for k in range(1,12):
 p=E/f'innovation2-batch{k:02d}'/'raw'
 v=[r for r in csv.DictReader((p/'per_target.csv').open()) if r['block'].startswith('dev-')]
 base={(q['target'],q['tape']):q for q in v if q['arm']=='six'}
 for q in v:
  n=q['arm']
  if n!='mle' and not n.startswith('I'):continue
  if k==9 and n=='I18':continue
  if q['proposals']!='6' or (q['target'],q['tape']) not in base:continue
  b=base[q['target'],q['tape']]
  if b['proposals']=='6':push(f'Batch{k:02d}',q['target'],n,q['tape'],int(b['unique']),int(q['unique']))
for k in range(40,43):
 p=next(E.glob(f'innovation2-*-wave{k}'))/'raw'
 for q in sorted(p.glob('live-dev-*-s*-a0/runtime.json')):
  stem=q.parent.name[:-2]
  for r in sorted(p.glob(stem+'a?/runtime.json')):
   arm=r.parent.name[-2:]
   if arm=='a0':continue
   for i in range(8):
    v=[d/f'pool_{i:03d}/pipeline_result.json' for d in [q.parent,r.parent]]
    if not all(a.is_file() for a in v):continue
    u,w=[read(a)['pools'][0] for a in v]
    assert u['target']==w['target']
    push(f'W{k}',u['target'],arm,stem.split('-')[3],u['selected_unique'],w['selected_unique'])
def write(n,v):
 with (B/'raw'/n).open('w') as f:
  w=csv.DictWriter(f,fieldnames=list(v[0]));w.writeheader();w.writerows(v)
write('prior_pairs.csv',L)
by=defaultdict(dict)
for z in L:
 k=(z['source'],z['arm'],z['target']);assert z['tape'] not in by[k]
 by[k][z['tape']]=z
S=[]
for (s,a,t),v in by.items():
 rows=list(v.values());d=[int(x['gain']) for x in rows]
 S.append(dict(source=s,arm=a,target=t,repeats=len(v),room=int(len(v)>=2 and max(x['base'] for x in rows)<3),all_gain=int(len(v)>=2 and min(d)>0),any_gain=int(max(d)>0),gains=','.join(map(str,d))))
write('prior_targets.csv',S)
md=['# 既有交付数据能提供什么监督','','仅核查兼容的开发配对。Batch01 至 11 取六提议 I 系列及普通 MLE 相对同批 six 的逐目标同带记录，排除无效的 Batch09-I18。W40–42 仅取同种子且两侧均有最终结果的 a1 等编辑方法相对 a0。缺失结果不填零，未把确认组、正式组或其他单次运行用于构造双带证据。','',
'|来源|方法与组成|至少两次配对|每次有余量|至少一次增产|至少两次且每次都增产|','|---|---|---|---|---|---|']
for s in sorted(set(t['source'] for t in S)):
 v=[z for z in S if z['source']==s]
 md.append('|'+ '|'.join(map(str,[s,len(v),sum(z['repeats']>=2 for z in v),sum(z['room'] for z in v),sum(z['any_gain'] for z in v),sum(z['all_gain'] for z in v)]))+'|')
md+=['','多次增产明细如下。只表示观察到的数量方向，不包含全部质量与时间护栏。']+[f"- {r['source']} {r['arm']} {r['target']}，增量 {r['gains']}" for r in S if r['all_gain']]
md+=['','筛查未入槽的方法不推算交付。历史编辑算法、时间优化、普通 MLE、不同架构的结果不能直接充作新主干同一动作的重复回报。负向或零收益是真实记录，也不能当成未观测替代候选的负标签。','',
'[配对原始计数](raw/prior_pairs.csv) · [重复情况](raw/prior_targets.csv)']
(B/'Prior_Labels.md').write_text('\n'.join(md)+'\n')
print('\n'.join(md[6:23]))
