import subprocess as sp,sys,psutil,os,time
os.sched_setaffinity(0,{20})
p=sp.Popen(['taskset','-c','2,4,6,12',sys.executable,'-Bu','src/bench.py'])
proc=psutil.Process(p.pid)
with open('raw/rss.csv','x') as f:
 print('t,parent_KiB,tree_KiB',file=f)
 while p.poll() is None:
  try:
   s=proc.memory_info().rss
   m=s+sum(q.memory_info().rss for q in proc.children(recursive=True))
   print(time.perf_counter(),s//1024,m//1024,sep=',',file=f)
  except psutil.Error:pass
  time.sleep(.005)
sys.exit(p.returncode)
