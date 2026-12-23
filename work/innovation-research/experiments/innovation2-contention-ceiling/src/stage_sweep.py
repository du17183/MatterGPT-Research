"""Fixed admission limits only. The online schedule never uses a runtime signal."""
import ast
from multiprocessing import get_context
import os
from pathlib import Path
import sys

import phase_probe

EXPERIMENTS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(EXPERIMENTS / "innovation2-wave7/src"))
import shared_geometry
from staged_bootstrap import main as pipeline


def instrument(path):
    tree = ast.parse(path.read_bytes(), filename=str(path))
    handoff, = [node for node in tree.body if isinstance(node, ast.Assign)
                and ast.unparse(node.targets[0]) == "backend.geometry"
                and ast.unparse(node.value) == "CpuGeometry(out, backend.config)"]
    handoff.value = ast.parse("_get_geometry(CpuGeometry, out, backend.config)", mode="eval").body
    pos, = [i for i, node in enumerate(tree.body) if isinstance(node, ast.Try)
            and any(isinstance(instr, ast.Assign) and ast.unparse(instr.targets[0]) == "result"
                    and ast.unparse(instr.value).startswith("backend.reconstruct(") for instr in node.body)]
    context = ast.parse("with _observe(core, out):\n    pass").body[0]
    context.body = [tree.body[pos]]
    tree.body[pos:pos+1] = ast.parse("from phase_probe import observe as _observe").body + [context]
    return compile(ast.fix_missing_locations(tree), str(path), "exec")


def dispatch(workers, pools, running, submit, rebuild):
    limit = int(os.environ["SWEEP_B3_CAP"])
    for folder, pool in sorted(pools.items()):
        assert len(pool["meta"]["requests"]) == 3
        assigned = pool.setdefault("assigned", set())
        pool_index = int(folder.name.rsplit("_", 1)[1])
        for index in range(3):
            if len(running) >= limit:
                return
            slot = (3*pool_index + index) % workers
            if index in assigned or slot in running:
                continue
            future = submit.submit(rebuild, pool["meta"], folder, index, pool["enqueue"], slot)
            assigned.add(index)
            pool["futures"].append(future)
            running[slot] = future


if __name__ == "__main__":
    if sys.argv[1] == "broker":
        phase_probe.GATE = get_context("fork").BoundedSemaphore(int(os.environ["SWEEP_GFN_CAP"]))
        shared_geometry.adapted_worker = instrument
        raise SystemExit(shared_geometry.main())
    # Reuse the same broker, warm proxies, and frozen D4. Only its worker entry changes.
    shared_geometry.__file__ = __file__
    pipeline(dispatch=dispatch, bootstrap_class=shared_geometry.SharedBootstrap)
