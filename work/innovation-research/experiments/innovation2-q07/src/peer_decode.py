"""Use completed periodic edges from sibling candidates to tilt live C2 sampling."""
import ast
from inspect import getsource
from pathlib import Path
import sys
from textwrap import dedent

import torch

EXPERIMENTS = Path(__file__).resolve().parents[2]
ORIGINAL = EXPERIMENTS / "innovation2-wave8/src/split_device.py"
sys.path[:0] = [str(ORIGINAL.parent), str(EXPERIMENTS / "innovation2-routing-ablation/src")]
from pool_selection import publish


def adapted_step(original, arm):
    source = dedent(getsource(original))
    if arm == "g1":
        for old, new in (("self.logits/.9", "self.logits/1.0"), ("cumsum(-1)>.9", "cumsum(-1)>.95")):
            if source.count(old) != 1:
                raise RuntimeError(f"Frozen sampler boundary changed: {old}")
            source = source.replace(old, new)
    if arm == "g3":
        for old, new in (
            ("    uniform=self.uniforms", "    probability=self.tilt(probability, allowed_now)\n    uniform=self.uniforms"),
            ("    touched=(self.nodes", "    self.record_edge(t, image)\n    touched=(self.nodes"),
        ):
            if source.count(old) != 1:
                raise RuntimeError(f"Frozen peer hook boundary changed: {old}")
            source = source.replace(old, new)
    scope = dict(original.__globals__)
    exec(compile(ast.parse(source), original.__code__.co_filename, "exec"), scope)
    return scope["step"]


def make_loop(base, arm):
    if arm == "g0":
        return base
    step = adapted_step(base.step, arm)
    if arm == "g1":
        return type("TemperatureControl", (base,), {"step": step})

    class PeerLoop(base):
        def __init__(self, decoder, size):
            super().__init__(decoder, size)
            n = len(self.nodes)
            self.node_width = n
            self.edge_width = n * n
            self.edge_count = self.edge_width * 27
            self.periodic_seen = torch.zeros((size, self.edge_count + 1), device="cuda", dtype=torch.bool)
            self.endpoint_seen = torch.zeros((size, self.edge_width + 1), device="cuda", dtype=torch.bool)
            self.completed_unique = torch.zeros(size, device="cuda", dtype=torch.long)
            self.shared = torch.zeros((size, size), device="cuda", dtype=torch.long)
            lane = torch.arange(size, device="cuda")
            self.anchor = lane[:, None] > lane[None, :]
            self.interventions = torch.zeros(size, device="cuda", dtype=torch.long)
            translation = {"-": 0, "o": 1, "+": 2}
            codes = [(9*translation[w[0]] + 3*translation[w[1]] + translation[w[2]])
                     if w in decoder.g.labels else 13 for w in map(decoder.g.itos.get, range(len(decoder.g.stoi)))]
            self.translation_code = torch.as_tensor(codes, device="cuda")

        @torch.inference_mode()
        def run(self, target, seed, mode):
            for state in (self.periodic_seen, self.endpoint_seen, self.completed_unique, self.shared, self.interventions):
                state.zero_()
            stats, rows = super().run(target, seed, mode)
            stats["peer_interventions"] = self.interventions.tolist()
            return stats, rows

        def endpoint_index(self, u, v):
            return torch.minimum(u, v) * self.node_width + torch.maximum(u, v)

        def tilt(self, probability, allowed_now):
            present = self.completed_unique
            union = present[:, None] + present[None, :] - self.shared
            similar = (20 * self.shared >= 11 * union) & (present[:, None] >= 4) & (present[None, :] >= 4)
            peers = similar & self.anchor
            pairs = self.endpoint_index(self.fst[:, None], self.nodes[None, :])
            marked = self.endpoint_seen.index_select(1, pairs.flatten()).reshape(
                self.size, self.size, self.node_width).transpose(0, 1)
            repeated = (marked & peers[:, :, None]).any(1)
            endpoints = probability.index_select(1, self.index_ids)
            alternate_mass = endpoints.masked_fill(repeated, 0.).sum(1)
            repeated_mass = endpoints.masked_fill(~repeated, 0.).sum(1)
            use = allowed_now & (self.phase == 1) & (alternate_mass >= .10) & (repeated_mass > 0.)
            self.interventions.add_(use.long())
            modified = endpoints * torch.where(repeated, .35, 1.)
            modified = modified / modified.sum(1, keepdim=True).clamp_min(1e-12)
            adjusted = probability.scatter(1, self.index_ids[None, :].expand(self.size, -1), modified)
            return torch.where(use[:, None], adjusted, probability)

        def record_edge(self, token, image):
            u, v = self.fst, self.snd
            endpoints = self.endpoint_index(u, v)
            move = self.translation_code.gather(0, token)
            move = torch.where(u > v, 26-move, torch.where(u == v, torch.minimum(move, 26-move), move))
            edge = endpoints * 27 + move
            new = image & ~self.periodic_seen.gather(1, edge[:, None])[:, 0]
            seen_in_peers = self.periodic_seen.index_select(1, edge) & new[None, :]
            simultaneous = (edge[:, None] == edge[None, :]) & new[:, None] & new[None, :]
            self.shared.add_(seen_in_peers.long() + seen_in_peers.T.long() + simultaneous.long())
            self.completed_unique.add_(new.long())
            self.periodic_seen.scatter_(1, torch.where(image, edge, self.edge_count)[:, None], image[:, None])
            self.endpoint_seen.scatter_(1, torch.where(image, endpoints, self.edge_width)[:, None], image[:, None])

    PeerLoop.step = step
    return PeerLoop


def main():
    arm = sys.argv.pop(1)
    if arm not in ("g0", "g1", "g3"):
        raise ValueError(arm)
    tree = ast.parse(ORIGINAL.read_bytes(), filename=str(ORIGINAL))
    start, = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main"]
    body, = [n for n in start.body if isinstance(n, ast.Try)]
    import_at, = [i for i, n in enumerate(body.body)
                  if isinstance(n, ast.ImportFrom) and n.module == "device_graph"]
    body.body[import_at+1:import_at+1] = ast.parse("DeviceLoop = _loop(DeviceLoop, _arm)").body
    finish, = [n for n in body.body if isinstance(n, ast.FunctionDef) and n.name == "finalize"]
    at, = [i for i, n in enumerate(finish.body)
           if isinstance(n, ast.Assign) and ast.unparse(n.targets[0]) == "dest"]
    finish.body[at:at] = ast.parse("rows = _publish(rows, stats, args.out, j, 's0n6g1')").body
    exec(compile(ast.fix_missing_locations(tree), str(ORIGINAL), "exec"),
         {"__name__": "__main__", "__file__": str(ORIGINAL), "_loop": make_loop,
          "_arm": arm, "_publish": publish})


if __name__ == "__main__":
    main()
