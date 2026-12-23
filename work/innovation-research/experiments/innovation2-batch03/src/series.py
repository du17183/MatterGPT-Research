from assess import *
import subprocess,time,os,fcntl
controls=['fixed','six','mle']
def execute(block,k,n):
 path=root(block,k,n)
 if not (path/'runtime.json').exists():
  assert not path.exists(),('incomplete',str(path))
  subprocess.run(['timeout','180','bash',str(B/'src/baseline.sh'),block,n,str(k)],check=True)
 val=arm(block,k,n)[1]
 print(block,k,n,val['valid'],val['unique'],round(val['seconds'],3),round(val['rate'],3),flush=True)
 return val
def schedule(phase,arms):
 trials=[(b,k) for k in range(1 if phase=='formal' else 2) for b in rosters() if b.startswith(phase+'-')]
 causes={}
 for j,(b,k) in enumerate(trials):
  order=controls.copy();random.Random(211+j).shuffle(order)
  c={a:execute(b,k,a) for a in order}
  rr=arms.copy()+(["ancestor","energy"] if phase=="dev" else []);random.Random(58000+j).shuffle(rr)
  for n in rr:
   if n in causes:continue
   t=execute(b,k,n)
   if n in ("ancestor","energy"):continue
   if n not in ['I11','I12'] and t['unique']<c['six']['unique']:
    causes[n]=f"{b} seed[{k}] {t['unique']} < {c['six']['unique']} (paired no-decline)"
   if phase=='formal' and t['rate']<=1.1*c['fixed']['rate']:causes[n]='strict group failure '+b
   save(A/(phase+'-futility.json'),causes)
  audit()
  if len(causes)==len(arms):break
 table=audit()
 passed=[]
 for n in arms:
  result=check(table,phase,n)
  if result.get('go'):passed.append(n)
 save(A/(phase+'-verdict.json'),{n:dict(**check(table,phase,n),early=causes.get(n),total=total(table,phase,n)) for n in arms})
 return passed
def main():
 lock=(B/'logs/series.lock').open('a')
 fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 test=screen();assert len(test)==22
 selected=[a for a in names if test[a]['admit']]
 for phase in ['dev','confirm','formal']:
  if not selected:break
  selected=schedule(phase,selected)
  print(phase,selected,flush=True)
 print('released',flush=True)
if __name__=='__main__':main()
