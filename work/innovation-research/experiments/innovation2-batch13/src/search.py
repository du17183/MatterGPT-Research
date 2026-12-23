from base13 import *
import re
rules={'integer':r'smith[_ -]?(normal|invariant|factor)|hermite[_ -]?normal|\b[hs]nf\b|_hnf|整数格|覆盖格|周期格|标准形|row_lattice|lift_components|periodic_lift|voltage_subgroup|有限指数|格指数',
'wind':r'winding|绕行|周期秩|周期维数|cycle_rep|cycle_rank|voltage_graph|gain_graph|电压图|平移子群',
'connect':r'连通性|不连通|分量感知|余树|生成森林|spanning.forest|is_connected|connected_components|forest_system',
'dsu':r'disjoint.set|union.?find|并查集|dynamic connectivity|动态连通|增量.{0,6}(矩阵|连通|分解|格|拓扑|秩)|class Forest|\bdsu\b|增量图',
'completion':r'可完成|可补全|补全判|完成性|剩余.{0,6}(预算|token|步数|长度)|lower_bound\(|viable.prefix|co.accessib|feasible.prefix|remaining.{0,10}(token|budget|edge)|rank.defic|可延拓',
'C3':r'(?<![A-Za-z0-9])C3(?![A-Za-z0-9])|拓扑约束|topology.constraint|拓扑掩码',
'C2':r'\bC2\b|allowed_ids\(|class (Prefix|Grammar|Masks)',
'backup_data':r'from.scratch|从零训练|随机初始化|低资源|数据效率|跨组成|data.efficien|low.resource|sample.efficien|data.scaling|unseen.composition',
'backup_flow':r'\bdiffusion\b|[Dd]3[Pp][Mm]|flow.match|离散扩散|流匹配|周期图扩散|离散流|maskgit|denois(ing|e)'}
rules={k:re.compile(v,re.I) for k,v in rules.items()}
index={z['path']:z['sha256'] for z in rows(T/'data/history_files.csv')}
roots=[P,E.parent/'archive/early',P.parent/'p15_20261122',*sorted(E.glob('innovation2-*'))]
for root in roots:
 if root==B or root==E/'innovation2-batch13':continue
 for path,dirs,files in os.walk(root):
  dirs[:]=sorted(a for a in dirs if a not in ('.git','__pycache__','official_repositories','node_modules','venv','.venv','site-packages','third_party') and not a.startswith(('pool_','live-')))
  for name in sorted(files):
   p=Path(path)/name
   if p.is_symlink() or not p.is_file():continue
   if p.suffix in ['.md','.py','.tsv','.sh'] or (p.suffix in ['.csv','.json','.txt'] and re.search('proposals|register|ablation|summary|protocol|catalog|result[s]?\\.|decision|manifest|catalog|plan|metrics|screen|algorithm',name,re.I) and p.stat().st_size<2_000_000):
    index.setdefault(str(p.relative_to(E.parent)),None)
print(len(index));stats=Counter()
with (D/'history_files.csv').open('w') as f,(D/'history_hits.csv').open('w') as o:
 w=csv.writer(f);w.writerow(['path','sha256',*rules.keys()]);v=csv.writer(o);v.writerow(['path','line','topic','sample'])
 for path,old in sorted(index.items()):
  raw=(E.parent/path).read_bytes();h=sha(raw)
  assert not old or old==h,path
  counts=Counter()
  for i,line in enumerate(raw.decode(errors='replace').splitlines(),1):
   for name,pat in rules.items():
    m=pat.search(line)
    if m:
     counts[name]+=1
     if counts[name]<=6:v.writerow([path,i,name,line[max(0,m.start()-65):m.end()+85].strip()])
  stats.update(counts);w.writerow([path,h,*[counts[k] for k in rules]])
print(stats)
