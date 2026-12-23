"""Frozen C2 two-step teacher, complete-support audit and reproducible real-prefix panel."""
import copy
import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
from time import perf_counter

import numpy as np
import torch
from data45 import START, START_SHA, get, sha, STOI, BOS, EOS, WINDOW, SYSTEMS
from constraints import Grammar
from mask30 import Prefix, Masks
from mtp45 import Architecture

OUT = Path(__file__).resolve().parents[1]
ROOT = OUT.parents[1]
EX = OUT.parent
STAGE = OUT / "P376_stratified_probability_validation"
PREVIOUS = EX / "P371_P375_historical_mtp_reassessment"
TEACHER = EX / "P45_advanced_sequence_architecture/runs/M3K2/step_2000/model.pt"
TEACHER_SHA = "9c165e3e1e0310295fcb7071995a2b81483b0a3a0eb6423397daeffbb8a284e7"
TRAIN_CSV = EX / "P27_pretrain_transfer/data_manifest/A_train.csv"
C2_PATHS = (ROOT/"p15_20261122/src/constraints.py", EX/"P30_constrained_curriculum/src/mask30.py")
PHASES = ("header", "atoms_declare", "atoms_first_endpoint", "edge_eos_forbidden", "edge_eos_allowed", "second", "image")
POLICIES = ("Top1", "Top2", "Top4", "Top8", "Adaptive32", "Adaptive32PlusExact")
IDS = {i: t for t, i in STOI.items()}
VOC = len(STOI)


def content_id(parts):
    return hashlib.sha256(json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def write_csv(path, records):
    if not records:
        raise ValueError(f"No records for {path}")
    with path.open("w", newline="") as stream:
        fields = list(dict.fromkeys(k for row in records for k in row))
        w = csv.DictWriter(stream, fields)
        w.writeheader()
        w.writerows(records)


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


def source_lock():
    identity = {
        "teacher_path": str(TEACHER), "teacher_sha256": sha(TEACHER),
        "student_base_path": str(START), "student_base_sha256": sha(START),
        "tokenizer_id_sha256": content_id(STOI), "temperature": 1.0, "forward_dtype": "float32",
        "softmax_dtype": "float64", "end_policy": "absorbing EOS",
        "window": WINDOW, "source_hashes": {str(p): sha(p) for p in (
            TRAIN_CSV, *C2_PATHS,
            EX/"P45_advanced_sequence_architecture/src/data45.py",
            EX/"P45_advanced_sequence_architecture/src/mtp45.py",
            EX/"P46_mtp_k2_replication/src/arch46.py",
            EX/"P46_mtp_k2_replication/src/train46.py",
            OUT/"manifests/prereg.md", OUT/"src/probability_audit.py",
        )},
    }
    if identity["teacher_sha256"] != TEACHER_SHA or identity["student_base_sha256"] != START_SHA:
        raise ValueError("Frozen teacher or base checksum mismatch")
    return identity


def teacher():
    torch.set_float32_matmul_precision("highest")
    model = Architecture("M3K2").eval()
    saved = torch.load(TEACHER, map_location="cpu", weights_only=True)
    model.load_state_dict(saved.get("model", saved), strict=True)
    model.requires_grad_(False)
    return model


def clone(state):
    s = copy.copy(state)
    s.words = state.words.copy()
    s.covered = state.covered.copy()
    s.keys = state.keys.copy()
    s.mask_interval = None
    return s


def legal(state, remaining, masks):
    a = tuple(sorted(masks.allowed_ids(state, remaining)))
    b = tuple(sorted(state.g.stoi[w] for w in state.allowed(remaining, 2)))
    if a != b or len(a) != len(set(a)):
        raise ValueError(("Mask differs from native State.allowed", state.phase, remaining, a, b))
    return a


def branch_states(state, support, remaining, masks):
    children = {}
    for token in support:
        child = clone(state)
        child.append(IDS[token])
        valid = legal(child, remaining-1, masks)
        implied = sum(1 << i for i in child.covered)
        if child.phase == "unknown" or not valid or child.coverage_bits != implied:
            raise ValueError(("Invalid branch", IDS[token], child.phase, remaining))
        if token == EOS and (child.phase != "ended" or valid != (EOS,)):
            raise AssertionError("Invalid terminal branch")
        children[token] = (child, valid)
    return children


def gather(model, requests, batch_size):
    outputs = [None] * len(requests)
    indices = sorted(range(len(requests)), key=lambda i: len(requests[i][0]))
    times = []
    for off in range(0, len(indices), batch_size):
        batch = indices[off:off+batch_size]
        lengths = [len(requests[i][0]) for i in batch]
        padded = max(lengths)
        x = torch.tensor([requests[i][0]+[EOS]*(padded-length) for i, length in zip(batch,lengths)],dtype=torch.long)
        p = torch.tensor([[requests[i][1]] for i in batch], dtype=torch.float32)
        sy = torch.eye(7)[[SYSTEMS.index(requests[i][2]) for i in batch]]
        start = perf_counter()
        z = model(x,p,sy)[torch.arange(len(batch)),torch.tensor(lengths)-1].cpu().numpy()
        elapsed = perf_counter()-start
        for row, i in enumerate(batch):
            outputs[i] = z[row].copy()
        times.append(dict(rows=len(batch), padded_length=padded, seconds=elapsed))
    return outputs, times


def probs(logits, support):
    p = np.zeros(VOC, dtype=np.float64)
    i = np.asarray(support)
    z = logits[i].astype(np.float64)
    z = np.exp(z-np.max(z))
    p[i] = z / z.sum()
    if not np.isfinite(p).all() or abs(p.sum()-1) > 1e-10:
        raise ValueError("Invalid softmax")
    return p


def sort_ids(p):
    return np.lexsort((np.arange(len(p)), -p))


def geometry(state):
    edges = sorted(state.keys)
    adj = defaultdict(list)
    for u,v,word in edges:
        z = np.array([{"-":-1, "o":0, "+":1}[w] for w in word])
        adj[u].append((v,z))
        adj[v].append((u,-z))
    potentials = {}
    cycle = []
    for u in range(state.n):
        if u in potentials:
            continue
        potentials[u] = np.zeros(3,dtype=np.int64)
        queue = [u]
        for a in queue:
            for b, z in adj[a]:
                tentative = potentials[a] + z
                if b not in potentials:
                    potentials[b] = tentative
                    queue.append(b)
                else:
                    cycle.append(tentative - potentials[b])
    rank = int(np.linalg.matrix_rank(np.asarray(cycle,dtype=np.float64))) if cycle else 0
    counts = Counter((u,v) for u,v,_ in edges)
    return rank, sum(x>1 for x in counts.values()), sum(u==v for u,v,_ in edges)


def make_panel(g, masks):
    with TRAIN_CSV.open(newline="") as stream:
        metadata = {row["Group_ID"]:row for row in csv.DictReader(stream)}
    train = get("A_train")
    choices = defaultdict(list)
    errors = []
    examples = {}
    # Retain only the best pre-defined rank per phase per archived group.
    for row in train:
        orig = metadata[row["group"]]
        s = Prefix(g)
        ids = row["ids"]
        if len(ids) > WINDOW + 1:
            errors.append(dict(group=row["group"], index=-1, reason="length exceeds frozen window"))
            continue
        per = {}
        for t, gold1 in enumerate(ids[1:]):
            remaining = WINDOW-t
            a = legal(s, remaining, masks)
            if gold1 not in a:
                errors.append(dict(group=row["group"], index=t, reason=f"logged gold not in native C2 support: {s.phase}:{IDS[gold1]}"))
                break
            if s.phase == "atoms":
                layer = "atoms_declare" if IDS[gold1] in g.elements else "atoms_first_endpoint"
            elif s.phase == "edge":
                layer = "edge_eos_allowed" if EOS in a else "edge_eos_forbidden"
            else:
                layer = s.phase
            if remaining>=2 and layer in PHASES:
                # Prioritize the requested span of phase/length/topology without looking at predictions.
                rankkey = content_id(("p376-design-v1", layer, orig["Material_ID"], row["group"], t))
                if layer not in per or rankkey < per[layer][0]:
                    per[layer] = (rankkey,t,a)
                examples.setdefault(layer,(row["group"], t))
            s.append(IDS[gold1])
        for phase,(key,t,a) in per.items():
            choices[phase].append((key,row,t,a,orig))
    selected, used_groups, used_materials = [], set(), set()
    eligible = {phase: len(items) for phase,items in choices.items()}
    for phase in PHASES:
        made = []
        for fresh in (True, False):
            for key,row,t,a,orig in sorted(choices[phase],key=lambda x:x[0]):
                if len(made)>=80:
                    break
                if (fresh and (row["group"] in used_groups or orig["Material_ID"] in used_materials)) or row["group"] in made:
                    continue
                tokens = row["ids"]
                seq = tokens[:t+1]
                s = Prefix(g)
                for word in seq[1:]:
                    s.append(IDS[word])
                rank, mult, self_image = geometry(s)
                record = dict(
                    id=content_id((row["group"], t, seq))[:24], group=row["group"], material_id=orig["Material_ID"],
                    cif_sha256=orig["CIF_SHA256"], phase=phase, native_phase=s.phase,
                    index=t, prefix=seq, original_slices=orig["SLICES"],
                    energy=row["energy"], system=row["system"], remaining=WINDOW-t,
                    gold_first=tokens[t+1], gold_second=tokens[t+2] if t+2<len(tokens) else None,
                    nodes=s.n, nodes_uncovered=s.n-len(s.covered),
                    remaining_node_capacity=len(masks.index_ids)-s.n,
                    edges=len(s.keys), edge_duplicate_visits=s.duplicates, cycle_rank=rank,
                    multi_edge_pairs=mult, self_images=self_image, current_u=s.u, current_v=s.v,
                    covered=sorted(s.covered), header=s.header, current_token=IDS[seq[-1]], eos_allowed=EOS in a,
                    allowed=list(a), provenance="P27 A_train", choices_first=len(a),
                )
                selected.append((record,s))
                made.append(row["group"])
                used_groups.add(row["group"])
                used_materials.add(orig["Material_ID"])
    write_json(STAGE/"panel_provenance.json", dict(eligible=eligible, source_rows=len(train), groups=len(used_groups),
               material_ids=len(used_materials), invalid_prefixes=errors, examples=examples))
    return selected


def kl(q,p):
    nz = q>0
    if (p[nz]==0).any():
        return float("inf")
    return float(np.dot(q[nz],np.log(q[nz]/p[nz])))


def normalized_sum(parts):
    p = parts.sum(axis=0)
    return p/p.sum()


def policy_counts(weights):
    cap = min(32,len(weights))
    n = int(np.searchsorted(np.cumsum(weights), .99, side="left")) + 1
    fail = n>cap
    return (1,2,4,8,min(n,cap),len(weights) if fail else n), fail


def compare(exact, q, retained):
    tv = float(np.abs(q-exact).sum()/2)
    if not np.isfinite(q).all() or abs(q.sum()-1)>1e-10 or tv>max(0,1-retained)+1e-10:
        raise AssertionError(("Invalid marginal or TV bound",tv,retained))
    r1 = [int(i) for i in sort_ids(exact) if exact[i]>0]
    r2 = [int(i) for i in sort_ids(q) if q[i]>0]
    return dict(tv=tv, kl_exact_to_approx=kl(exact,q), kl_approx_to_exact=kl(q,exact),
                top1_agree=int(r1[0]==r2[0]), top5_overlap=len(set(r1[:5])&set(r2[:5]))/len(r1[:5]))


def phase_input(row):
    return row["prefix"],row["energy"],row["system"]


def main():
    torch.set_num_threads(6)
    torch.set_num_interop_threads(1)
    g = Grammar(STOI)
    masks = Masks(g)
    lock = source_lock()
    write_json(OUT/"manifests/execution_lock.json",lock)
    m = teacher()
    panel = make_panel(g,masks)
    write_csv(STAGE/"P376_Prefix_Manifest.csv",[row for row,_ in panel])
    print(f"P376 selected {len(panel)} prefix states",flush=True)
    timings, exact_rows, retention, differences, gold, equivalence = [],[],[],[],[],[]
    branch_lines, branch_logits, branch_probability, node_logits, q_storage = [],[],[],[],[]
    with torch.inference_mode():
        first, receipt = gather(m, [phase_input(row) for row,_ in panel],40)
        timings.extend(dict(stage="first", **r) for r in receipt)
        # Work on tiles of prefixes to keep branch model working set bounded.
        audited = set()
        for offset in range(0,len(panel),20):
            pending, transition_tiles = [],[]
            for row, state in panel[offset:offset+20]:
                start = perf_counter()
                branches = branch_states(state, row["allowed"], row["remaining"], masks)
                timing = perf_counter()-start
                row_map = {}
                for token in row["allowed"]:
                    if token != EOS:
                        row_map[token] = len(pending)
                        pending.append((row["prefix"]+[token], row["energy"],row["system"]))
                transition_tiles.append((row,branches,row_map,timing))
            logits, receipt = gather(m, pending, 48)
            timings.extend(dict(stage="branch", **r) for r in receipt)
            for k,(row,branches,row_map,timing) in enumerate(transition_tiles):
                start = perf_counter()
                zfirst = first[offset+k]
                p1 = probs(zfirst,row["allowed"])
                node_logits.append(zfirst)
                order = [int(v) for v in sort_ids(p1) if p1[v]>0]
                weights = np.array([p1[v] for v in order])
                vals = []
                for token in order:
                    child,support = branches[token]
                    z = None if token == EOS else logits[row_map[token]]
                    if z is None:
                        dist = np.zeros(VOC,dtype=np.float64)
                        dist[EOS] = 1.
                    else:
                        dist = probs(z,support)
                    vals.append(dist)
                    branch_lines.append(dict(id=row["id"], branch=token, branch_first_mass=float(p1[token]),
                        phase_after=child.phase, legal_second=support, closed_edge=child.phase=="edge" and row["native_phase"]=="image",
                        forward=z is not None, gold_second_contribution=None if row["gold_second"] is None else float(p1[token]*dist[row["gold_second"]])))
                    branch_logits.append(np.full(VOC,np.nan,np.float32) if z is None else z)
                    branch_probability.append(dist)
                vd = np.stack(vals)
                weighted = vd*weights[:,None]
                exact = weighted.sum(axis=0)
                support2 = set().union(*(set(c[1]) for c in branches.values()))
                if set(np.flatnonzero(exact)) != support2 or abs(exact.sum()-1)>1e-10:
                    raise AssertionError(("Reference support or normalization",row["id"]))
                identifying = dict(id=row["id"], group=row["group"], phase=row["phase"], remaining=row["remaining"],
                                   cycle_rank=row["cycle_rank"], nodes_missing=row["nodes_uncovered"],
                                   n=row["nodes"], edges=row["edges"], multi_edge=row["multi_edge_pairs"], self_images=row["self_images"])
                q_storage.append(exact)
                if row["phase"] not in audited:
                    single, _ = gather(m, [phase_input(row)],1)
                    d0 = float(np.max(np.abs(zfirst-single[0])))
                    independent_orders = [(row["prefix"]+[token],row["energy"],row["system"]) for token in order if token!=EOS]
                    singles, _ = gather(m, independent_orders,1)
                    j = iter(singles)
                    max_diff = d0
                    partials = []
                    for i, token in enumerate(order):
                        if token == EOS:
                            partials.append(vd[i])
                        else:
                            single_branch = next(j)
                            max_diff=max(max_diff,float(np.max(np.abs(single_branch-logits[row_map[token]]))))
                            partials.append(probs(single_branch,branches[token][1]))
                    sing = (np.stack(partials)*probs(single[0], row["allowed"])[order,None]).sum(axis=0)
                    tv_ref = float(np.abs(sing-exact).sum()/2)
                    equivalence.append(dict(**identifying,max_logits_absolute=max_diff,tv=tv_ref,
                        pass_gate=max_diff<=5e-4 and tv_ref<=1e-4))
                    audited.add(row["phase"])
                p_path = vd[order.index(row["gold_first"])]
                gold_id = row["gold_second"]
                p_g = None if gold_id is None else float(p_path[gold_id])
                q_g = None if gold_id is None else float(exact[gold_id])
                ent = float(-np.dot(weights,np.log(weights)))
                nz = exact[exact>0]
                entropy2 = float(-np.dot(nz,np.log(nz)))
                gold.append(dict(**identifying,gold_first=row["gold_first"],gold_second=gold_id,
                    p_gold_first=float(p1[row["gold_first"]]), gold_path=p_g, marginal=q_g,
                    delta=None if p_g is None else q_g-p_g,
                    gold_path_nll=None if p_g is None else (-np.log(p_g) if p_g>0 else float("inf")),
                    marginal_nll=None if q_g is None else (-np.log(q_g) if q_g>0 else float("inf")),
                    severe_drop=p_g is not None and p_g>=.50 and q_g<=.05,
                    q_entropy=entropy2, tv_against_gold_path=float(np.abs(exact-p_path).sum()/2)))
                ns, fail = policy_counts(weights)
                exact_rows.append(dict(**identifying,branches=len(order),logical_second=len(row_map),q_sum=float(exact.sum()),
                    legal_second_union=json.dumps(sorted(support2)), unique_second_masks=len(set(c[1] for c in branches.values())),
                    entropy_first=ent, entropy_second=entropy2, transition_mask_s=timing,
                    distribution_s=perf_counter()-start, first_gold_mass=float(p1[row["gold_first"]]), phase_checks="PASS"))
                for name,n in zip(POLICIES,ns):
                    k_eff = min(len(order),n)
                    mass = float(weights[:k_eff].sum())
                    ph = normalized_sum(weighted[:k_eff])
                    retention.append(dict(**identifying,policy=name,k=k_eff,total_branches=len(order),first_entropy=ent,
                        retained_mass=mass, omitted_mass=max(0,1-mass),cap_fail=fail and name.startswith("Adaptive32")))
                    differences.append(dict(**identifying,policy=name,**compare(exact,ph,mass),
                        gold_second_mass=None if gold_id is None else float(ph[gold_id])))
            if offset%100==0:
                print("full enumeration",offset+len(transition_tiles), "of",len(panel),flush=True)
    endpoints = {
        "P376_Exact_Marginal_Reference.csv":exact_rows, "P376_TopK_Retained_Mass.csv":retention,
        "P376_TV_KL_Results.csv":differences, "P376_Gold_Token_Mass.csv":gold,
        "batch_singleton_equality.csv":equivalence, "frozen_forward_timing.csv":timings,
    }
    for name,rows in endpoints.items():
        write_csv(STAGE/name,rows)
    with (STAGE/"branch_receipts.jsonl").open("w") as stream:
        for item in branch_lines:
            stream.write(json.dumps(item,allow_nan=False)+"\n")
    np.savez_compressed(STAGE/"frozen_exact_distributions.npz", q=np.stack(q_storage), first_logits=np.stack(node_logits),
                        second_logits=np.stack(branch_logits), second_probability=np.stack(branch_probability))
    print("Complete",len(panel),len(branch_lines),"CUDA initialized",torch.cuda.is_initialized(),flush=True)
    assert not torch.cuda.is_initialized()


if __name__ == "__main__":
    main()
