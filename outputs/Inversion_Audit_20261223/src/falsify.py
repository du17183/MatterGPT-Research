# Thin adapter. The original reserved cohorts stay closed.
from pathlib import Path
import sys
mode=sys.argv[1]
f=Path('src')/(mode+'.py')
code=f.read_text()
if mode=='inputs':
 code=code.replace(' old=set()',""" scopes={'dev':scopes['dev'],'external':['wave'+str(i) for i in range(2,9)]+['236-fixed','diverse-pools','routing-ablation','routing-confirm','routing-diverse-select','contention-ceiling','i11-rescue','i11-factorial']}
 old=set()""")
 code=code.replace("q=json.load(open(p))","q=json.load(open(p))\n    for qrow in q: qrow.setdefault('draw',qrow.get('id'))")
else:
 code=code.replace("['B','F','W']","['external']")
assert code!=f.read_text()
sys.argv=sys.argv[1:]
exec(compile(code,str(f),'exec'),{'__name__':'__main__','__file__':str(f)})
