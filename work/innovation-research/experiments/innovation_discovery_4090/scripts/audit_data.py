"""Assign development identities without admitting historical endpoint rows."""
from collections import Counter, defaultdict
from hashlib import sha256
from math import gcd
from pathlib import Path
import csv
import json
import re
import sys

from pymatgen.core import Composition, Element
import networkx as nx

repo, out = map(Path, sys.argv[1:])
restore = repo / "recovery_assets" / "restored"
data = restore / "data"
elements = {e.symbol for e in Element}
digest = lambda text: sha256(text.encode()).hexdigest()

def symbols(text):
    tokens = text.strip().split()
    start = next(i for i, token in enumerate(tokens) if token in elements)
    end = next((i for i in range(start, len(tokens)) if tokens[i] not in elements), len(tokens))
    return tokens[start:end], tokens[end:]

def key(formula):
    co = Composition(formula).reduced_composition.get_el_amt_dict()
    divisor = gcd(*(int(v) for v in co.values()))
    return " ".join(f"{e}:{int(v)//divisor}" for e, v in sorted(co.items()))

def anon_family(atoms, tail):
    # Screening identity for period-agnostic quotient families. It ignores the voltage
    # coordinates and allows chemical relabeling by using only stoichiometric counts.
    # It is not a crystallographic structure matcher.
    graph = nx.Graph()
    counts = Counter(atoms)
    graph.add_nodes_from(range(len(atoms)))
    for i, elem in enumerate(atoms):
        graph.nodes[i]["n"] = str(counts[elem])
    multiplicity = Counter(tuple(sorted((int(i),int(j)))) for i,j in zip(tail[::3],tail[1::3]))
    for (i,j), number in multiplicity.items():
        graph.add_edge(i,j,n=str(number))
    return nx.weisfeiler_lehman_graph_hash(graph, node_attr="n",edge_attr="n")

def read_csv(path):
    with path.open(newline="") as handle:
        return list(csv.DictReader(handle))

historical = defaultdict(set)
rosters = [
    ("P116", next(restore.glob("experiments/P116_*/manifests/test_targets.json")), "composition_formula"),
    ("P406", next(restore.glob("experiments/P401_*/manifests/independent.json")), "raw"),
    ("P410", next(restore.glob("experiments/P407_*/manifests/formal_jobs.json")), "raw"),
]
target_formula = {}
for name, path, field in rosters:
    roster = json.loads(path.read_text())
    if not isinstance(roster, list) or not roster:
        raise ValueError(f"Expected an identity roster: {path}")
    for entry in roster:
        if field == "raw":
            if not entry[field]:
                historical[target_formula[entry["target"]]].add(name)
                continue
            atoms, _ = symbols(entry[field])
            formula = dict(Counter(atoms))
        else:
            formula = entry[field]
            target_formula[entry["target_id"]] = key(formula)
        historical[key(formula)].add(name)
    print(name, len(roster), "identity rows")

hashes = {}
for line in (restore / "SHA256SUMS").read_text().splitlines():
    if "  " in line:
        hash_value, name = line.split("  ",1)
        hashes[name.removeprefix("./")] = hash_value
sources = [
    "data/raw/alex_crystalnn_bandgap_nonmetal_shuffled.csv", "data/raw/cifs_filtered.json",
    "data/raw/train_data.csv", "data/raw/val_data.csv",
    "data/splits/train.csv", "data/splits/val.csv", "data/splits/test.csv",
    "data/splits/split_manifest_v2.json", "data/metadata/structure_groups.csv",
]
fields = ["path","sha256","restoration_manifest_match","source_class","admission","terms"]
with (out / "Data_Provenance_Manifest.csv").open("w") as handle:
    w = csv.DictWriter(handle,fields)
    w.writeheader()
    for relative in sources:
        h = sha256((restore/relative).read_bytes()).hexdigest()
        auth = h == hashes.get(relative)
        if relative.startswith("data/splits") or relative.endswith("structure_groups.csv"):
            if not auth:
                raise ValueError(f"Data failed restoration digest: {relative}")
        is_alex = "alex_" in relative
        w.writerow(dict(path=relative,sha256=h,restoration_manifest_match=auth,
                        source_class="Recovered Alex band-gap subset of 280033 rows" if is_alex else "Recovered project data or identity manifest",
                        admission="EXCLUDED_NO_SOURCE_STRUCTURE_ID" if is_alex else "LOCAL_RESEARCH_SUBJECT_TO_IDENTITY",
                        terms="Recovered restricted inputs, local only; upstream record v1 cites CC BY 4.0; complete original distribution remains unverified" if is_alex else "Local project recovery; no redistribution in this research package"))
group = {(i["split"],int(i["row"])):i["group_id"] for i in read_csv(data/"metadata/structure_groups.csv")}
rows = []
for split in ("train","val","test"):
    for index, record in enumerate(read_csv(data/"splits"/f"{split}.csv")):
        raw = record["SLICES"].strip()
        atoms, tail = symbols(raw)
        formula = key(dict(Counter(atoms)))
        matching = historical.get(formula,set())
        role = "training" if split=="train" else ("development" if split=="val" else "historical_project_test")
        if role == "development" and int(digest(formula)[:8],16)%5 == 0:
            role = "calibration"
        if matching:
            role = "historical_formal_exclusion"
        rows.append(dict(split=split,index=index,raw=raw,raw_sha256=digest(raw),composition=formula,
                         structure_group=group[(split,index)],screening_family=anon_family(atoms,tail),atoms=len(atoms),
                         phase=record["crystal_system"],property=float(record["formation_energy_per_atom"]),
                         gap=float(record["band_gap"]),historical_formal=";".join(sorted(matching)),role=role))
# Fix development/calibration first, excluding conflicts with known historical
# project test identities. Then admit frozen training rows only if all three keys
# are disjoint from either active hold-out role and the project test.
fields = ("composition","structure_group","screening_family")
held = {name: {r[name] for r in rows if r["role"] in ("historical_project_test","historical_formal_exclusion")} for name in fields}
for role in ("development","calibration","training"):
    admitted = []
    for row in rows:
        if row["role"] == role:
            conflict = [name for name in fields if row[name] in held[name]]
            if conflict:
                row["role"] = "group_overlap_exclusion"
                row["conflict_with_previous_role"] = ";".join(conflict)
            else:
                admitted.append(row)
    for row in admitted:
        for name in fields:
            held[name].add(row[name])

(out/"datasets"/"historical_formal_composition_hashes.json").write_text(json.dumps(sorted(digest(k) for k in historical),indent=2)+"\n")
counts=Counter(r["role"] for r in rows)
print(counts)
for a,b in [("training","development"),("training","calibration"),("development","calibration")]:
    for name in fields:
        assert not ({r[name] for r in rows if r["role"]==a} & {r[name] for r in rows if r["role"]==b})
for row in rows:
    row["allow_train"] = row["role"]=="training"
    row["allow_retrieval"] = row["role"]=="training"
    row["data_source"] = f"data/splits/{row['split']}.csv"
with (out/"Data_Split_Overlap_Audit.csv").open("w") as handle:
    w=csv.DictWriter(handle,[k for k in rows[0] if k!="raw"]+["conflict_with_previous_role"])
    w.writeheader()
    w.writerows({k:v for k,v in r.items() if k!="raw"} for r in rows)
# Deterministic low-cost queue, excluding duplicate compositions. No member of
# the past three formal rosters can enter by reduced composition.
seen = set()
queue = []
for r in sorted((r for r in rows if r["role"]=="development" and 2<=r["atoms"]<=12),
                key=lambda r: digest(r["raw_sha256"]+"/p446-baseline")):
    if r["composition"] not in seen:
        seen.add(r["composition"])
        queue.append(r)
    if len(queue)==16:
        break
(out/"datasets"/"development_queue.local.json").write_text(json.dumps(queue,indent=2)+"\n")
(out/"datasets"/"audit_counts.json").write_text(json.dumps(dict(roles=dict(counts),development_queue=len(queue),
                    historical_compositions=len(historical),confirmation="NOT_ADMITTED"),indent=2)+"\n")
