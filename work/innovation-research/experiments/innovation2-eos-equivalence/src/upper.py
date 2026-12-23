"""CPU-only ceiling of one in-place continuation at an equivalent completion."""
from collections import Counter
from dataclasses import dataclass
from inspect import getsource
from itertools import combinations
import json
import os
from pathlib import Path
import sys

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
EXP = ROOT.parent
REPO = EXP.parent
REF = ROOT.parents[3] / "slices-inverse-generation"
Q01 = EXP / "innovation2-q01-oracle"
Q07 = EXP / "innovation2-q07"
sys.path[:0] = [str(EXP / child / "src") for child in (
    "innovation2-routing-ablation", "innovation2-routing-diverse-select", "innovation2-wave3")]
from pool_selection import structure
from canonical_voltage import canonical
from check_c2 import Grammar, Masks, Prefix, snapshot
from action_residual import SYSTEMS, model_env as frozen_model_env

TRIPLES = tuple(combinations(range(6), 3))
EQUAL_TOLERANCE = 1e-5


def read(path):
    return json.loads(path.read_bytes())


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n")


@dataclass
class Panel:
    name: str
    target: dict
    rows: list
    selected: dict
    subsets: list
    evaluated: Path
    variants: list


def q01():
    rosters = {item["structure_group"]: item for path in (Q01/"config").glob("roster-*.json")
               for item in read(path)}
    block_index = Counter()
    for evidence in read(Q01 / "raw/oracle-audit.json")["targets"]:
        case = evidence["block"]
        folder = Q01/"raw"/f"block-{case}"/f"pool_{block_index[case]:03d}"
        block_index[case] += 1
        rows = read(folder/"queue.json")
        target = rosters[evidence["target"]]
        assert all(x["target_id"] == target["structure_group"] for x in rows)
        yield Panel("Q01", target, rows, evidence["selected"]["A3"], evidence["combinations"], Q01, [])


def q07(phase):
    scheme = read(Q07/"config"/f"{phase}.json")
    for case, row in scheme["cohorts"].items():
        roster = read(Q07/"config"/f"roster-{case}.json")
        for i, target in enumerate(roster):
            cases = {}
            for arm in row["order"]:
                stem = f"{phase}-{case}-{arm}"
                pool = Q07/"raw/pool-audit"/f"{stem}-{i:03d}"
                rows = read(Q07/"raw"/f"{stem}-generate/proposal-ledger"/f"{i:03d}.json")["proposals"]
                for entry in rows:
                    assert entry["target_id"] == target["structure_group"]
                cases[arm] = rows, read(pool/"summary.json"), pool/"six"
            base, evaluation, _ = cases.pop("g0")
            yield Panel(f"Q07-{phase}", target, base, evaluation["selected"],
                        evaluation["subsets"], Q07, [(arm, rows, pool) for arm,(rows,_,pool) in cases.items()])


def observation_records(panel):
    known = {i: set() for i in range(6)}
    pairs = {ij: set() for ij in combinations(range(6), 2)}
    exact = {}
    records = {}
    for value in panel.subsets:
        order = tuple(value["order"])
        exact[tuple(sorted(order))] = value["unique"]
        path = panel.evaluated / value["path"] / "pools.json"
        if not path.exists():
            assert value["frozen_empty_terminal"]
            for lane in order:
                known[lane].add(False)
            continue
        saved, = read(path)
        assert saved["pool_e3"] == value["unique"]
        rows = saved["rows"]
        for lane, row in zip(order, rows, strict=True):
            assert row["id"] == panel.rows[lane]["request_id"]
            known[lane].add(row["valid"])
            records[lane] = row
        for i,j in combinations(range(3), 2):
            if rows[i]["valid"] and rows[j]["valid"]:
                pairs[tuple(sorted((order[i],order[j])))].add(rows[i]["e3"] == rows[j]["e3"])
    assert set(exact) == set(TRIPLES)
    assert all(len(v) == 1 for v in known.values())
    valid = {i: next(iter(k)) for i,k in known.items()}
    return valid, pairs, exact, records


def normalized_key(row):
    key, components, rank = structure(row["slices"].split())
    return canonical(key) if components == 1 and rank == 3 else None


def token_support(mask, tokens):
    state = Prefix(mask.g)
    for symbol in tokens:
        state.append(symbol)
    return sorted(mask.allowed_ids(state, 415-len(tokens)))


def upper(original, known, pairs, lanes):
    # For k>=1, the other at most two retained originals are independently evaluated.
    # An ideal new output can always be placed after any retained originals.
    maximum = original
    for k in range(1, min(3, len(lanes))+1):
        for spent in combinations(sorted(lanes), k):
            extras = [x for x in range(6) if x not in spent]
            for retained in combinations(extras, 3-k):
                reasonable = [x for x in retained if known[x]]
                if len(reasonable) == 2:
                    flags = pairs[tuple(sorted(reasonable))]
                    # Include the distinct case if any archived ordering permits it.
                    assert flags
                    existing = 2 if False in flags else 1
                else:
                    existing = len(reasonable)
                maximum = max(maximum, k+existing)
    return maximum


def observer(panel, mask):
    valid, pairwise, exact, records = observation_records(panel)
    original = max(exact.values())
    rows = [dict(x, tokens_text=x["slices"].split(), key=normalized_key(x)) for x in panel.rows]
    triggers = []
    seen = {}
    eos = mask.g.stoi["<"]
    for i, row in sorted(enumerate(rows), key=lambda item:(len(item[1]["tokens_text"]),item[0])):
        key = row["key"]
        if key is None or row["status"]!="EOS":
            continue
        if key not in seen:
            seen[key] = i
            continue
        legal = token_support(mask, row["tokens_text"])
        assert eos in legal
        trigger = dict(lane=i, anchor=seen[key], valid=valid[i], legal=legal, donors=[], model=None)
        if len(legal) > 1:
            candidates = [("g0-same-pool", panel.rows, None)]+panel.variants
            for arm, alternatives, pool in candidates:
                source = read(pool/"pools.json")[0]["rows"] if pool and (pool/"pools.json").is_file() else None
                for j, donor in enumerate(alternatives):
                    assert donor["seed"] == row["seed"] and donor["condition"] == row["condition"]
                    donor_text = donor["slices"].split()
                    if len(donor_text) <= len(row["tokens_text"]) or donor_text[:len(row["tokens_text"])] != row["tokens_text"]:
                        continue
                    alternate_key = normalized_key(donor)
                    if alternate_key is None or alternate_key==key:
                        continue
                    is_valid = source[j]["valid"] if source is not None else valid[j] if pool is None else False
                    same_seed = donor["reconstruction_seed"] == row["reconstruction_seed"] and j == i
                    trigger["donors"].append(dict(arm=arm,lane=j,valid=is_valid,same_seed=same_seed,
                        in_original_pool=any(alternate_key==r["key"] for r in rows),
                        next_token=donor_text[len(row["tokens_text"])]))
        triggers.append(trigger)
    return dict(panel=panel.name, target=panel.target, rows=rows, valid=valid, pairs=pairwise,
                baseline=panel.selected["unique"], originally_possible=original, triggers=triggers,
                structural=upper(original, valid, pairwise, [v["lane"] for v in triggers if len(v["legal"]) > 1]))


def load_cpu(seed):
    text = getsource(frozen_model_env)
    assert text.count(".cuda()") == 1
    scope = dict(frozen_model_env.__globals__)
    exec(compile(text.replace(".cuda()", ".cpu()"), frozen_model_env.__code__.co_filename, "exec"), scope)
    return scope["model_env"](REPO, REF, seed)


def distributions(logits, legal):
    masked = torch.full_like(logits, -torch.inf)
    masked[legal] = logits[legal] / .9
    p0 = masked.softmax(-1)
    boundary = masked.topk(50).values[-1]
    masked = masked.masked_fill(masked<boundary, -torch.inf)
    values, ids = torch.sort(masked, descending=True)
    shift = values.softmax(-1).cumsum(-1) > .9
    shift = torch.cat((torch.zeros_like(shift[:1]), shift[:-1]))
    p = masked.masked_fill(shift.scatter(0, ids, shift), -torch.inf).softmax(-1)
    return p0,p


def cpu_replay(observations, grammar):
    groups = {key: [] for key in (9301,9302,9303)}
    for obs in observations:
        for t in obs["triggers"]:
            if len(t["legal"])>1:
                row = obs["rows"][t["lane"]]
                groups[row["seed"]].append((obs,t,row))
    eos = grammar.stoi["<"]
    provenance = {}
    for seed, jobs in groups.items():
        model, hidden, _, _, _, _, draw, hashes = load_cpu(seed)
        provenance[seed] = hashes
        jobs.sort(key=lambda row:len(row[2]["tokens_text"]))
        for start in range(0,len(jobs),8):
            batch = jobs[start:start+8]
            tokens = [[grammar.stoi[">"]] + [grammar.stoi[w] for w in x[2]["tokens_text"]] for x in batch]
            length = max(map(len,tokens))
            inp = torch.tensor([z+[eos]*(length-len(z)) for z in tokens],dtype=torch.long)
            props = torch.tensor([[x[0]["target"]["property"]] for x in batch],dtype=torch.float32)
            syms = torch.nn.functional.one_hot(torch.tensor([SYSTEMS.index(x[0]["target"]["phase"])
                                                              for x in batch]), 7).float()
            with torch.inference_mode():
                logits = model(inp, prop=props, sym=syms)[0]
                hidden.clear()
                for i, (obs, trigger, row) in enumerate(batch):
                    last = len(tokens[i])-1
                    raw, p = distributions(logits[i,last], trigger["legal"])
                    uniform = float(np.random.default_rng(row["sampling_seed"]).random((6,416))[trigger["lane"],last])
                    reconstructed = int(draw(p[None,:],torch.tensor([uniform],dtype=torch.float64))[0])
                    mass = float(raw[eos])
                    alternate = [grammar.itos[j] for j in trigger["legal"] if j!=eos and p[j]>0.]
                    unresolved = reconstructed != eos or abs(mass-.90)<EQUAL_TOLERANCE
                    trigger["model"] = dict(eos_before_top_p=mass, eos_after_top_p=float(p[eos]),
                                            actual_eos_replayed=reconstructed==eos, borderline_or_mismatch=unresolved,
                                            supported_non_eos=alternate, admitted_optimistically=bool(alternate) or unresolved)
        del model
        print(f"CPU checkpoint {seed}: replayed {len(jobs)} archived EOS decisions",flush=True)
    return provenance


def aggregate(observations):
    panels = {}
    for panel in ("Q01","Q07-pilot","Q07-holdout"):
        items = [x for x in observations if x["panel"]==panel]
        counts = Counter()
        targets = []
        for obs in items:
            got = obs["baseline"]
            oracle = obs["originally_possible"]
            triggers = obs["triggers"]
            actionable = [t["lane"] for t in triggers if t["model"] and t["model"]["admitted_optimistically"]]
            optimized = upper(oracle,obs["valid"],obs["pairs"],actionable)
            counts.update(dict(compositions=1, baseline_a3=got, original_pool_oracle=oracle,
                structural_ceiling=obs["structural"], model_support_ceiling=optimized,
                structural_triggers=len(triggers), c2_continuable=sum(len(x["legal"])>1 for x in triggers),
                cpu_support_open=sum(bool(x["model"]["supported_non_eos"]) for x in triggers if x["model"]),
                optimistic_support_open=len(actionable),
                midpoint_uncertain=sum(x["model"]["borderline_or_mismatch"] for x in triggers if x["model"]),
                actual_branch_witnesses=sum(y["valid"] for t in triggers for y in t["donors"]),
                same_seed_witnesses=sum(y["valid"] and y["same_seed"] for t in triggers for y in t["donors"]),
                same_seed_nonpool_sampled_witnesses=sum(y["valid"] and y["same_seed"] and not y["in_original_pool"]
                                                        for t in triggers for y in t["donors"]),
                target_gains_model=optimized>oracle,
            ))
            targets.append(dict(target=obs["target"]["structure_group"], baseline=got, original=oracle,
                               structural=obs["structural"], supported=optimized, triggers=triggers))
        panels[panel] = dict(summary=counts,targets=targets)
    return panels


if __name__=="__main__":
    assert os.environ.get("CUDA_VISIBLE_DEVICES") == ""
    torch.set_num_threads(8)
    torch.set_num_interop_threads(1)
    grammar=Grammar(read(snapshot)["stoi"])
    mask=Masks(grammar)
    panels=list(q01())+list(q07("pilot"))+list(q07("holdout"))
    observations=[observer(panel,mask) for panel in panels]
    prelogits=aggregate(observations)
    print(json.dumps({k:dict(v["summary"]) for k,v in prelogits.items()},ensure_ascii=False),flush=True)
    provenance=cpu_replay(observations,grammar)
    report=aggregate(observations)
    save(ROOT/"raw/upper-bound.json",dict(panels=report,provenance=provenance))
    print(json.dumps({k:dict(v["summary"]) for k,v in report.items()},ensure_ascii=False))
