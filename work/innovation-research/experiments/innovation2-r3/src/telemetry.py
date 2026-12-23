"""Sample host and GPU condition during a paired replay without timing inside the runner."""
from argparse import ArgumentParser
import json
from pathlib import Path
from subprocess import Popen,run,TimeoutExpired
from time import perf_counter


CORES=(0,2,4,6,8,10,12,14,16)


def text(path):
    try:
        return Path(path).read_text().strip()
    except OSError:
        return None


def sample():
    now=perf_counter()
    try:
        gpu=run(["nvidia-smi","--query-gpu=temperature.gpu,power.draw,clocks.sm,utilization.gpu,memory.used",
                 "--format=csv,noheader,nounits"],capture_output=True,text=True,timeout=.8)
        device=gpu.stdout.strip() if gpu.returncode==0 else None
    except TimeoutExpired:
        device=None
    return dict(at=now,cpu_pressure=text("/proc/pressure/cpu"),io_pressure=text("/proc/pressure/io"),
                memory_pressure=text("/proc/pressure/memory"),gpu_temp_power_clock_usage_memory=device,
                cpu_khz={c:text(f"/sys/devices/system/cpu/cpu{c}/cpufreq/scaling_cur_freq") for c in CORES})


def main():
    arg=ArgumentParser()
    arg.add_argument("output",type=Path)
    arg.add_argument("command",nargs="+")
    args=arg.parse_args()
    with args.output.open("x",buffering=1) as stream:
        benchmark=Popen(args.command)
        while benchmark.poll() is None:
            stream.write(json.dumps(sample())+"\n")
            try:
                benchmark.wait(timeout=1)
            except TimeoutExpired:
                pass
        return benchmark.returncode


if __name__=="__main__":
    raise SystemExit(main())
