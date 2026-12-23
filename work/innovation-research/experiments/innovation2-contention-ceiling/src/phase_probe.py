"""Time and statically admit GFN-FF helper calls in the frozen B3 worker."""
from contextlib import contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
from time import perf_counter, process_time


# Set once in the broker, before it forks its six machine-pinned workers.
GATE = None


def usage():
    lines = Path("/proc/self/schedstat").read_text().split()
    return int(lines[0]), int(lines[1])


@contextmanager
def observe(core, out):
    if GATE is None:
        raise RuntimeError("The B3 worker did not inherit the static GFN-FF limit")
    native = core.run_gfnff_helper
    calls = []

    def admitted(nbf_text):
        queued = perf_counter()
        with GATE:
            started = perf_counter()
            cpu = process_time()
            running, ready = usage()
            try:
                return native(nbf_text)
            finally:
                finished = perf_counter()
                cpu_elapsed = process_time() - cpu
                running_end, ready_end = usage()
                calls.append(dict(
                    ready=queued, start=started, end=finished, cpu_s=cpu_elapsed,
                    run_queue_s=(ready_end-ready)/1e9, kernel_scheduled_s=(running_end-running)/1e9,
                    nbf_sha256=sha256(nbf_text.encode()).hexdigest(),
                    atoms=int(nbf_text.splitlines()[0].strip()),
                ))

    started = perf_counter()
    core.run_gfnff_helper = admitted
    try:
        yield
    finally:
        core.run_gfnff_helper = native
        (out / "gfnff_probe.json").write_text(json.dumps(dict(
            configured_cap=int(os.environ["SWEEP_GFN_CAP"]), core=list(os.sched_getaffinity(0)),
            entered=started, exited=perf_counter(), calls=calls,
        ), allow_nan=False, indent=2) + "\n")
