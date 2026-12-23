from pathlib import Path
import json,os,csv,numpy as np,pandas as pd
G=Path(os.environ['G'])
old=pd.read_csv(G/'results/pergraph.csv').query('family=="GFN" and K==500 and U==20 and arm=="Join"')
sl={a['id']:a for a in json.load(open(G/'raw/crystals.json'))}
ans=[]
for v in old.itertuples():
 x=np.fromfile(G/'data/g'/(v.id+'.bin'),np.int32).reshape(-1,66)
 n=len(x);p=sl[v.id]['natoms']
 graph=[tuple(int(z)-1 for z in r[:r[-1]]) if r[-1]!=1 else () for r in x]
 eligible=int(n==p*27)
 period=p if eligible else n
 seenstep=set();seenevent=set();seenout=set();words=set()
 scans=events=count=unique_steps=align=0
 for i in range(period):
  rows=[tuple(w-r for w in graph[r]) for r in range(i,n,period)]
  longest=max(rows,key=len)
  for row in rows:
   it=iter(longest);align+=int(all(t in it for t in row))
 def scan(vtx,path):
  global scans,events
  for w in (start if not path else graph[vtx]):
   if len(path)==4 and w!=r and r not in graph[w]:continue
   scans+=1;child=path+(w-r,);seenstep.add((r%period,child))
   if w==r:
    if len(path)>=2:emit(child)
   elif w-r not in path:
    if len(child)==5:
     if r in graph[w]:emit(child+(0,))
    else:scan(w,child)
   if len(found)>=20 or len(ev)>=500:break
 def emit(path):
  global events
  seenevent.add((r%period,path));ev.append(path);events+=1
  key=tuple(sorted(path))
  if key not in found:
   found.add(key);order.append(path);seenout.add((r%period,path))
 for r,row in enumerate(graph):
  first=next((i for i,w in enumerate(row) if w!=0),None)
  if first is None or x[r,64]==1:continue
  start=(row[first],)+row[:first]+row[first+1:]
  found=set();order=[];ev=[]
  scan(r,())
  if order:words.add((r%period,tuple(order)))
  count+=len(order)
 assert scans==v.visits and events==v.emitted and count==v.classes,(v.id,scans,v.visits,events,v.emitted)
 ans.append(dict(id=v.id,n=n,p=p,eligible=eligible,subseq=align,visits=scans,step_min=len(seenstep),events=events,event_min=len(seenevent),classes=count,rep_min=len(seenout),distinct_rows=len(words),us=v.us))
a=pd.DataFrame(ans);a.to_csv('results/bound.csv',index=False)
print(a.groupby('eligible').sum(numeric_only=True).to_string())
print('scans bound',1-a.step_min.sum()/a.visits.sum(),'events bound',1-a.event_min.sum()/a.events.sum())
print('weighted',1-(a.step_min/a.visits.replace(0,np.nan)*a.us).fillna(a.us).sum()/a.us.sum())

