from pathlib import Path
import csv,hashlib,os,re,collections
B=Path(__file__).resolve().parents[1]
root=B.parents[1]
rules={
"dpp":r'\bdpp|_dpp|k.dpp|determinantal|slogdet|logdet|行列式点过程',
"mmr":r'\bmmr|_mmr|marginal relevance|边际相关',
"pareto":r'pareto|non.?dominat|帕累托|多目标|非支配',
"maxsum":r'max.?(sum|dispersion)|sum.?(divers|dispersion)|最大和|总距离|距离和|sum\(.{0,40}(dist|pair|d\[)',
"maxmin":r'max.?min|farthest|最远点|minimum.pair|最小两两|最小成对|k.?center',
"cover":r'submodular|facility.?location|k.?medoid|次模|子模|medoids|覆盖优化',
"exact":r'combinations\(|精确组合|精确集合|穷举|集合优化|集合选择|子集选择|subset.selection',
"risk":r'uncertainty.aware|robust.sub|鲁棒.{0,4}选择|风险.{0,3}选择|不确定性.{0,6}选择|worst.case|rank.dominan|stochastic.dominan',
"d4":r'(?<![A-Za-z0-9])D[1-5](?![A-Za-z0-9])|select111|p0_error|quality.fallback|quality.anchor|质量锚点|quality.filter'}
rx={k:re.compile(v,re.I) for k,v in rules.items()}
code=set('.py .pyx .sh .bash .ipynb .cu .c .cpp .cxx .h .hpp .rs .jl .R .m .java .f .f90 .js .ts .go'.split())
index=set()
for top in ['archive','experiments','src','scripts','tests']:
 for path,ds,fs in os.walk(root/top):
  d=Path(path)
  ds[:]=sorted(s for s in ds if s not in {'.git','__pycache__','node_modules','venv','.venv','site-packages','third_party','official_repositories'} and not s.startswith('replay-b') and d/s!=B)
  for name in fs:
   p=d/name
   if p.is_symlink() or not p.is_file():continue
   if p.suffix in code|{'.md'} or (p.suffix in {'.csv','.tsv','.txt','.json','.yaml'} and re.search('proposals|register|ablation|summary|protocol|catalog|result[s]?\.|decision|manifest|plan|metrics|screen|algorithm|ranking',name,re.I) and p.stat().st_size<2000000):index.add(p)
print(len(index))
with (B/'raw/source_index.csv').open('w') as f,(B/'raw/source_hits.csv').open('w') as o:
 w=csv.writer(f);w.writerow(['path','code','sha256',*rx]);v=csv.writer(o);v.writerow(['path','line','topic','sample'])
 for p in sorted(index):
  data=p.read_bytes(); a=str(p.relative_to(root)); counts=collections.Counter()
  for n,line in enumerate(data.decode(errors='replace').splitlines(),1):
   for k,x in rx.items():
    m=x.search(line)
    if m:
     counts[k]+=1
     if counts[k]<=6:v.writerow([a,n,k,line[max(0,m.start()-80):m.end()+105].strip()])
  w.writerow([a,int(p.suffix in code),hashlib.sha256(data).hexdigest(),*[counts[k] for k in rx]])
