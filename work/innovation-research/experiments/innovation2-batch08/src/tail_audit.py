from pathlib import Path
import csv,json
B=Path(__file__).resolve().parents[1]
R=B/'raw'
key='dev-b:1'
data={r['arm']:r for r in csv.DictReader((R/'performance.csv').open()) if r['panel']==key}
lines=['# B 面板第二套种子的长尾','','从启动至各里程碑的墙钟秒。B3 单槽和 relax 事件的用时分别列出，两者存在包含关系。','','|方法|生成结束|B3 最后结束|最后 D4|最慢 B3 槽|单槽秒|该槽 relax 秒|状态|','|---|---|---|---|---|---|---|---|']
rows=[]
for arm,d in data.items():
 root=R/f'live-dev-b-1-{arm}'
 read=lambda f:json.loads(f.read_bytes())
 v=[]
 for f in root.glob('pool_*/draw-*/receipt.json'):
  r=read(f)
  rx=sum(e['seconds'] for e in r['events'] if e['stage']=='relax')
  end=read(f.parent.with_suffix('.runtime.json'))['end']-read(root/'runtime.json')['start']
  row=[arm,r['case'],r['full_wall_s'],rx,end,r['result']['status'],str(f.relative_to(B))]
  v.append(row);rows.append(row)
 z=max(v,key=lambda x:x[2])
 lines.append('|'+arm+'|'+'|'.join(f'{float(d[q]):.3f}' for q in ['last_gen','last_b3','seconds'])+f'|[{z[1]}]({z[-1]})|{z[2]:.3f}|{z[3]:.3f}|{z[5]}|')
 if arm=='I20':
  assert abs(z[4]-float(d['last_b3']))<.001
lines+=['','I20 相对同底座晚 0.503 秒生成完，末个 B3 晚 16.145 秒，整个面板晚 15.734 秒。JVASP-29551-0 最后完成，单槽 18.226 秒，relax 事件约占该槽的 95.10%，结果为几何拒收。现有证据定位到松弛阶段，不能推断所有使用该模块的样本都慢，也不能据此分解松弛器内部原因。全程计入该次运行，不删除、不补做。另三组交付分别是 21、19、20，对照为 21、21、19。其余组也无持续增量。']
(B/'Tail_Audit.md').write_text('\n'.join(lines)+'\n')
with (R/'tail_audit.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['arm','id','wall','relax','end','status','receipt']);w.writerows(rows)
