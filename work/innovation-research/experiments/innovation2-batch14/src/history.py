from paths14 import *
import re
pat={k:re.compile(v,re.I) for k,v in dict(dfm=r'\b(DFM|CTMC|CatFlow|SimGFM|DeFoG)\b|discrete.{0,10}flow|离散流|离散概率路径|跳跃率|probability.velocity',flow=r'flow.?match|流匹配|crystalflow|spflow',diff=r'\bdiffusion\b|扩散|denois|gfs184|PMD189|D3PM|corrupt\(',set_group=r'joint.{0,20}(edge|state|channel)|multi.?edge|多重边|边组|联合转移|group_ids|normalized_set|gauge.feasible',axial=r'axis.aligned|axial|轴向|平移纤维|平移线|translation.line|translation.fiber|simultaneous.jump|block.jump').items()}
files={r['path']:r['sha256'] for r in rows(H/'data/history_files.csv')}
for root in [E.parent/'archive',*sorted(E.glob('innovation2-*'))]:
 if root==B:continue
 for x in root.rglob('*.py'):
  if {'.git','site-packages','third_party','official_repositories','node_modules','.venv','venv','__pycache__'}.intersection(x.parts) or x.is_symlink():continue
  files.setdefault(str(x.relative_to(E.parent)),None)
stats=Counter();idx=[];hits=[]
for rel,h in sorted(files.items()):
 b=(E.parent/rel).read_bytes(); assert not h or sha(b)==h,rel
 lines=b.decode(errors='replace').splitlines()
 vals={}
 for k,p in pat.items():
  vv=0
  for i,l in enumerate(lines,1):
   m=p.search(l)
   if m:
    vv+=1
    if vv<=4:hits.append(dict(path=rel,line=i,topic=k,snippet=l[max(0,m.start()-40):m.end()+90]))
  vals[k]=vv;stats[k]+=int(vv>0)
 idx.append(dict(path=rel,sha256=sha(b),**vals))
dumpcsv(D/'history_index.csv',idx);dumpcsv(D/'history_hits.csv',hits);print(len(idx),stats)
