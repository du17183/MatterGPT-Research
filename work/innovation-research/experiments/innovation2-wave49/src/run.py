from metrics import *
import subprocess,time,os,fcntl
def checks(block,k,names):
 table={};items=[]
 for n in names:
  it,table[n]=arm(block,k,n);items+=it
  if n!='fixed':
   base=root(block,k,'S0')
   here=root(block,k,n)
   for i in range(rosters()[block]['count']):
    rel=f'proposal-ledger/{i:03d}.json'
    old,v=[read(f.with_name(f.name+'-generate')/rel) for f in (base,here)]
    assert len(v['selected'])==3 and old['selected']==v['selected']
    assert ref.compact_trace(read(base/f'pool_{i:03d}/queue.json'))==ref.compact_trace(read(here/f'pool_{i:03d}/queue.json'))
    if k==1:
     prior=root(block,0,n)
     first=read(prior.with_name(prior.name+'-generate')/rel)
     assert first['selected']==v['selected'] and ref.compact_trace(v['proposals'])==ref.compact_trace(first['proposals'])
     assert canonical(here/f'pool_{i:03d}')==canonical(prior/f'pool_{i:03d}')
 save(A/f'checked-{block}-{k}.json',dict(table=table,items=items))
 return table
def execute(s,k,n,deadline):
 path=root(s,k,n)
 if (path/'runtime.json').exists():return
 assert not path.exists() and not path.with_name(path.name+'-generate').exists(),('incomplete',str(path))
 print(time.strftime('%F %T'),s,k,n,flush=True)
 t=time.perf_counter()
 subprocess.run(['timeout','-k','3',str(deadline),'bash',str(B/'src/baseline.sh'),s,n,str(k)],check=True)
 val=arm(s,k,n,False)[1]
 print(s,k,n,val['valid'],val['unique'],round(val['seconds'],4),round(val['rate'],4),'shell',round(time.perf_counter()-t,4),flush=True)
def main():
 lock=(B/'logs/series.lock').open('a')
 fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 subprocess.run(['sha256sum','-c','config/pre.sha256'],check=True,stdout=subprocess.DEVNULL)
 plan=read(B/'config/protocol.json')
 for v in plan['order']:
  s,k=v['block'],v['k']
  if (A/f'checked-{s}-{k}.json').exists():continue
  for n in v['order']:execute(s,k,n,plan['deadline_seconds'])
  checks(s,k,v['order'])
  print('verified',s,k,flush=True)
 print('released',flush=True)
if __name__=='__main__':main()
