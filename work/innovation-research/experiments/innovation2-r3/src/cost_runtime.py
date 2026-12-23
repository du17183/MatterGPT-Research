"""Protect critical-path geometry from contention on shared CPU lanes."""
import json
from pathlib import Path
import sys
from time import perf_counter

from readiness_runtime import Readiness, broker, pipeline

HERE = Path(__file__).resolve().parent
HISTORICAL = HERE.parents[1] / "innovation2-wave7"
sys.path.insert(0, str(HISTORICAL / "src"))
from reconstruction_schedule import Dispatch
from adaptive_runtime import PRIMARY_CORE_COUNT, PROXY_NAMES


class CostAware(Readiness):
    broker_entry = Path(__file__)

    def __init__(self, *args):
        super().__init__(*args)
        weights = json.loads((HISTORICAL / "config/357-cost-weights.json").read_bytes())["weights"]
        self.cost = Dispatch("critical", weights)

    def dispatch(self, count, pools, running, executor, rebuild):
        now = perf_counter()
        broker_status = self.broker.poll()
        ready = broker_status is None and self.ready.is_file()
        if not self.device_done and (self.context.parent / "generation_process.json").is_file():
            self.device_done = True
            self.trace.append(dict(action="generation_finished", at=now-self.started))
        if not pools:
            return
        if self.first_pool is None:
            self.first_pool = now
            self.trace.append(dict(action="first_release", at=now-self.started, broker_ready=ready))
        self.proxy.lane("p0")
        if ready or now-self.first_pool >= .55:
            self.proxy.lane("alignn")
        if self.device_done and self.selector is None:
            self.select_lane(self.worker_env)

        # A live broker justifies waiting longer than a private geometry load.
        # After the deadline, probe a single lane while it is still booting.
        booting = not ready and broker_status is None
        overdue = now-self.started >= 12 and now-self.first_pool >= 5
        if booting and (not overdue or any(
            self.routes.get(self.cores[slot]) == "private" for slot in running
        )):
            return
        for folder, info in pools.items():
            if "cost_jobs" in info:
                continue
            estimates = [self.cost.duration(row) for row in info["meta"]["requests"]]
            info["cost_jobs"] = dict(estimates=estimates, waiting=set(range(len(estimates))), active={})

        for slot, core in enumerate(self.cores):
            if slot in running:
                continue
            lent = slot >= PRIMARY_CORE_COUNT
            if lent and not self.lease_ready(core, ready):
                continue
            eligible = []
            for folder, info in pools.items():
                jobs = info["cost_jobs"]
                unfinished = len(jobs["waiting"]) + sum(not task.done() for task in jobs["active"].values())
                for draw in jobs["waiting"]:
                    estimate = jobs["estimates"][draw]
                    if lent and estimate > (1.0 if core == 16 else 1.55):
                        continue
                    age = now-info["enqueue"]
                    score = .09*age + .65/unfinished + (-estimate if lent else estimate)
                    eligible.append((score, folder, draw))
            if not eligible:
                continue
            _, folder, draw = max(eligible, key=lambda task: (task[0], -int(task[1].name[-3:]), -task[2]))
            info = pools[folder]
            jobs = info["cost_jobs"]
            route = "shared" if ready else "private"
            self.routes[core] = route
            task = executor.submit(rebuild, info["meta"], folder, draw, info["enqueue"], slot)
            jobs["waiting"].remove(draw)
            jobs["active"][draw] = task
            info["futures"] = [jobs["active"][index] for index in sorted(jobs["active"])]
            running[slot] = task
            self.trace.append(dict(action="dispatch", at=perf_counter()-self.started, pool=folder.name,
                draw=draw, request=info["meta"]["requests"][draw]["request_id"], core=core, route=route,
                lent=lent, broker_ready=ready, predicted_primary_s=jobs["estimates"][draw]))
            if booting:
                break

    def lease_ready(self, core, ready):
        if not ready or not self.device_done:
            return False
        if core == 16:
            warm = any((self.context.parent / "selector_resident").glob("*/warm.json"))
            return warm and not self.selecting
        lane = self.proxy.lanes[PROXY_NAMES[core]]
        return lane.is_ready() and lane.backlog() == 0


def main():
    if sys.argv[1] == "broker":
        return broker()
    generation = Path(sys.argv[4]).resolve()
    state = None

    def build(source, ref, out, mode):
        nonlocal state
        state = CostAware(source, ref, out, mode, generation, "adaptive")
        return state

    def dispatch(*args):
        state.dispatch(*args)

    return pipeline(dispatch=dispatch, bootstrap_class=build)


if __name__ == "__main__":
    raise SystemExit(main())
