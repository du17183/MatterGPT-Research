"""Bound physical CPU, resident worker count and refinement concurrency."""
import os
from pathlib import Path


def cpu_map(wanted):
    groups={}
    for cpu in sorted(os.sched_getaffinity(0)):
        folder=Path(f"/sys/devices/system/cpu/cpu{cpu}/topology")
        socket=(folder/"physical_package_id").read_text().strip()
        core=(folder/"core_id").read_text().strip()
        groups.setdefault((socket,core),cpu)
    sockets={}
    for (sock,_),cpu in groups.items():
        sockets.setdefault(sock,[]).append(cpu)
    group=max(sockets.values(),key=len)
    if len(group)<wanted+1:
        raise RuntimeError("Insufficient distinct same-NUMA physical cores")
    # Prefer cores with low measured occupancy at the preflight instant.
    import time
    def ticks():
        ans={}
        for line in Path("/proc/stat").read_text().splitlines():
            fields=line.split()
            if fields and fields[0][3:].isdigit() and fields[0].startswith("cpu"):
                values=list(map(int,fields[1:9]))
                ans[int(fields[0][3:])]=(sum(values),values[3]+values[4])
        return ans
    a=ticks()
    time.sleep(.15)
    b=ticks()
    def capacity(i):
        x,y=a[i],b[i]
        return (1-(y[1]-x[1])/max(1,y[0]-x[0]), i)
    return sorted(group,key=capacity)[:wanted+1]


class Allocator:
    def __init__(self, cores, refine_limit):
        self.cores=set(cores)
        self.refine_limit=refine_limit
        self.running={}

    def permitted(self,stage):
        return bool(self.cores) and (stage!=2 or sum(s==2 for _,s in self.running.values())<self.refine_limit)

    def reserve(self,pid,stage):
        if pid in self.running or not self.permitted(stage):
            raise RuntimeError("Resource allocation conflict")
        cpu=min(self.cores)
        self.cores.remove(cpu)
        try:
            for task in Path(f"/proc/{pid}/task").iterdir():
                try: os.sched_setaffinity(int(task.name),{cpu})
                except ProcessLookupError: pass
        except FileNotFoundError:
            self.cores.add(cpu)
            raise
        self.running[pid]=(cpu,stage)
        return cpu

    def free(self,pid):
        v=self.running.pop(pid,None)
        if v is not None:self.cores.add(v[0])
        return v
