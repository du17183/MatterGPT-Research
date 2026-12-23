import json,sys,random,os,subprocess,concurrent.futures
from pathlib import Path
B=Path(__file__).resolve().parents[1]
menu=json.loads((B/'config/menu.json').read_bytes())
def one(args):
 s,c=args;py=str(B.parents[3]/'slices-inverse-generation/.venv-alignn/bin/python') if s=='alignn' else sys.executable
 ids=[k for k in menu[s] if k.isdigit()]
 for r in range(3):
  random.Random(44197+r).shuffle(ids)
  for k in ids:
   m='test'+k+'-'+str(r)
   with open('logs/search-'+s+'.log','a') as f:
    subprocess.run(['taskset','-c',str(c),py,'-Bu','src/profile_cpu.py',s,m],check=True,timeout=65,stdout=f,stderr=f)
with concurrent.futures.ThreadPoolExecutor(3) as t:list(t.map(one,zip(menu,(4,8,12))))
