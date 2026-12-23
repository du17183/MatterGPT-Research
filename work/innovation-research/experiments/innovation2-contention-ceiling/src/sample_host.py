"""Collect aligned CPU pressure and core-frequency samples off the worker cores."""
import json
from pathlib import Path
import sys
from time import perf_counter, sleep

CORES = (0, 2, 4, 6, 8, 10, 12, 14, 16)


def cpu_pressure():
    try:
        return Path("/proc/pressure/cpu").read_text().strip()
    except OSError:
        return None


def freq(core):
    p = Path(f"/sys/devices/system/cpu/cpu{core}/cpufreq/scaling_cur_freq")
    try:
        return int(p.read_text().strip())
    except (OSError, ValueError):
        return None


if __name__ == "__main__":
    with Path(sys.argv[1]).open("x", buffering=1) as output:
        while True:
            row = dict(at=perf_counter(), cpu_pressure=cpu_pressure(),
                       core_khz={cpu: freq(cpu) for cpu in CORES})
            print(json.dumps(row), file=output)
            sleep(.5)
