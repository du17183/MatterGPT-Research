"""Off-core RSS sampler. Report summed RSS, with shared pages counted more than once."""
import sys,select,os
from time import sleep
os.sched_setaffinity(0,{20})
scale=os.sysconf('SC_PAGE_SIZE')/1048576
print('ready',flush=True)
for line in sys.stdin:
    if line.strip()=='exit':break
    paths=['/proc/'+pid+'/statm' for pid in line.split()]
    peaks=[0.,0.]
    count=0
    while True:
        m=[]
        for p in paths:
            with open(p) as f:m.append(int(f.read().split()[1])*scale)
        peaks=[max(peaks[0],m[0]),max(peaks[1],sum(m))]
        count+=1
        if count==1: print('ready',flush=True)
        if select.select([sys.stdin],[],[],0.005)[0]:break
    assert sys.stdin.readline().strip()=='end'
    print(*peaks,count,flush=True)
