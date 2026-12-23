"""Bind authenticated Q09 re-encodings and create group-exclusive edge tasks."""
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import csv
from hashlib import sha256
from itertools import combinations
from random import Random
import re

from periodic import ARCHIVE, EXPS, REF, ROOT, Graph, ITOS, alternate, c2, key, read, save, native

Q09 = EXPS / "innovation2-q09"
REENCODED = Q09 / "raw/recovery.json"
PUBLIC = Q09 / "data/mp20-public-train.csv"
EXPECTED = "133bab58dba02d316f9f91174839f17802dce648be4e8659d1a42b32b97fa01d"
CONFIG = read(ROOT / "config/protocol.json")


def digest(path):
    with path.open("rb") as stream:
        h = sha256()
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def rows(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def historic_exposure():
    result = {}
    for path in sorted(EXPS.glob("*/config/*.json")):
        if path.parent.parent == ROOT:
            continue
        data = read(path)
        if isinstance(data, list):
            composition = {key(r["raw"]) for r in data if isinstance(r, dict) and isinstance(r.get("raw"), str)}
            if composition:
                result[str(path.relative_to(EXPS))] = composition - {()}
    restored = REF / "recovery_assets/restored/data/splits"
    for split in ("val", "test"):
        path = restored / f"{split}.csv"
        result["restored/" + path.name] = {key(row["SLICES"]) for row in rows(path)}
    # The P120-P125 evaluation manifests use local structure IDs. Resolve both
    # graph and source compositions where recoverable from their held-out rows.
    from pymatgen.core import Composition
    for num in range(120,126):
        for path in sorted(ARCHIVE.glob(f"P{num}_*/data/**/*.csv")):
            if not re.search("panel|roster|held|split|subset|audit|plan",path.stem,re.I):
                continue
            seen = set()
            for row in rows(path):
                lower = {k.lower(): v for k,v in row.items() if k}
                if lower.get("split", "").lower() in ("train", "training"):
                    continue
                formula = lower.get("formula") or lower.get("composition") or lower.get("reduced_formula")
                text = lower.get("slices") or lower.get("sequence")
                if text and key(text):
                    seen.add(key(text))
                elif formula:
                    try:
                        counts = Composition(formula).reduced_composition.get_el_amt_dict()
                        if all(n == int(n) for n in counts.values()):
                            seen.add(tuple(sorted((atom,int(n)) for atom,n in counts.items())))
                    except (ValueError, TypeError):
                        continue
            if seen:
                result[str(path.relative_to(ARCHIVE))] = seen
    return result


def build_structure(job):
    split, item, text, composition = job
    graph = Graph.parse(text)
    assert graph.slices() == text and tuple(sorted(composition)) == key(graph.slices()), item["group"]
    assert c2(text) and native(text), item["group"]
    canon = graph.quotient()
    edges = [graph.normalized_edge(i) for i in range(len(graph.edges))]
    counts = Counter(edges)
    positions = [j for j in range(1,len(edges)) if counts[edges[j]] == 1]
    rng = Random(CONFIG["dataset_seed"] + int(sha256(item["group"].encode()).hexdigest()[:12],16))
    rng.shuffle(positions)
    examples = []
    for pos in positions[:(3 if split=="train" else 2)]:
        target = edges[pos]
        examples.append(dict(task=1,position=pos,target=target))
        choices = alternate(graph,pos)
        rng.shuffle(choices)
        for observed in choices:
            corrupted = graph.edit(pos,observed)
            if corrupted.shape()[1:] == (1,3) and c2(corrupted.slices()) and corrupted.quotient() != canon:
                examples.append(dict(task=3,position=pos,target=target,observed=observed))
                break
    return dict(group=item["group"],material=item["material"],source_row=item["source_row"],
                cif_sha256=item["cif_sha256"],composition=composition,energy=item["energy"],gap=item["band_gap"],
                phase=item["reencoded"]["system"],z0_q09=item["reencoded"]["z0"],
                indexed_quotient_sha256=sha256(repr(canon).encode()).hexdigest(),slices=text,examples=examples)


def build_real(exposure):
    panel = EXPS / "innovation2-cross-wave40"
    clean = {}
    seen = Counter()
    pair_total = Counter()
    for roster in sorted(panel.glob("config/roster-dev-*.json")):
        cohort = roster.stem.removeprefix("roster-")
        targets = read(roster)
        for path in sorted(panel.glob(f"raw/live-{cohort}-s*-a0-generate/proposal-ledger/*.json")):
            rows = read(path)["proposals"]
            target = targets[int(path.stem)]
            assert len(rows)==6 and rows[0]["target_id"]==target["structure_group"]
            valid = []
            for entry in rows:
                seen["archived_proposals"] += 1
                if entry["status"]!="EOS" or not entry["native_parse"]:
                    continue
                text = entry["slices"]
                graph = Graph.parse(text)
                composition = key(text)
                assert composition in exposure and composition == key(target["raw"])
                assert c2(text,forced_initial=True)
                valid.append(graph)
                identifier = target["structure_group"] + "-" + str(entry["sampling_seed"]) + "-" + str(entry["draw"])
                clean[identifier] = dict(id=identifier,slices=text,composition=composition,
                                         energy=target["property"],gap=target["gap"],phase=target["phase"])
            for first,second in combinations(valid,2):
                if first.nodes!=second.nodes:
                    continue
                pair_total["same_indexed_nodes"] += 1
                shape1=Counter(first.normalized_edge(i) for i in range(len(first.edges)))
                shape2=Counter(second.normalized_edge(i) for i in range(len(second.edges)))
                left=list((shape1-shape2).elements())
                right=list((shape2-shape1).elements())
                if len(left)==len(right)==1:
                    pair_total["single_replacement"] += 1
                    if left[0][:2]==right[0][:2]:
                        pair_total["single_same_endpoint_replacement"] += 1
                if len(left)==len(right)==0:
                    pair_total["exact_indexed_edges"] += 1
    ordered=list(clean.values())
    return ordered,dict(seen,unique_eligible=len(ordered),pair_diagnostics=pair_total)


def main():
    bank=read(REENCODED)
    assert bank["source_identity_and_label_matches"]==bank["total_public_cif_reencoded"]==len(bank["rows"])==20000
    assert digest(PUBLIC)==EXPECTED and bank["official_source"]["sha256"]==EXPECTED
    source=rows(PUBLIC)
    exposure_by_source=historic_exposure()
    exposure=set().union(*exposure_by_source.values())
    real,real_summary=build_real(exposure)
    by_formula=defaultdict(list)
    flow=Counter()
    for row in bank["rows"]:
        reencoded=row["reencoded"]
        raw=source[int(row["source_row"].split(":")[-1])]
        assert (row["material"],row["cif_sha256"])==(raw["material_id"],sha256(raw["cif"].encode()).hexdigest()),row["group"]
        assert float(raw["formation_energy_per_atom"])==row["energy"] and float(raw["band_gap"])==row["band_gap"]
        text=" ".join(ITOS[i] for i in reencoded["ids"][1:-1])
        formula=key(text)
        if formula in exposure:
            flow["history_excluded"]+=1
        elif len(formula)<2:
            flow["elemental_excluded"]+=1
        else:
            by_formula[formula].append((row,text,formula))
            flow["remaining"]+=1
    chooser=Random(CONFIG["dataset_seed"])
    formulas=sorted(by_formula)
    chooser.shuffle(formulas)
    output={}
    with ProcessPoolExecutor(max_workers=8) as workers:
        for split in ("test","validation","train"):
            count=CONFIG[f"{split}_structures"]
            picked=[]
            while len(picked)<count:
                formula=formulas.pop()
                picked+=by_formula[formula]
            used=set(q[2] for q in picked)
            assert not used & exposure
            exposure.update(used)
            vals=list(workers.map(build_structure,((split,*q) for q in picked),chunksize=24))
            assert all(any(t["task"]==1 for t in r["examples"]) for r in vals)
            save(ROOT / ("data/"+split+".json"),vals)
            output[split]=dict(structures=len(vals),compositions=len(used),independent_q09_graph_keys=len({r["z0_q09"] for r in vals}),
                examples=Counter(t["task"] for r in vals for t in r["examples"]),formula_set=sorted(used),
                edges=Counter(len(Graph.parse(r["slices"]).edges) for r in vals))
            print(split,{k:v for k,v in output[split].items() if k not in ("formula_set","edges")},flush=True)
    hashes=[]
    for split in output:
        vals=read(ROOT / "data" / (split+".json"))
        graph_keys={v["indexed_quotient_sha256"] for v in vals}
        assert not any(graph_keys & groups for groups in hashes)
        hashes.append(graph_keys)
    save(ROOT / "data/archived-real.json",real)
    save(ROOT / "data/splits.json",{s:[dict(group=r["group"],material=r["material"],composition=r["composition"],
                                           cif_sha256=r["cif_sha256"],quotient=r["indexed_quotient_sha256"])
                                      for r in read(ROOT/"data"/(s+".json"))] for s in output})
    save(ROOT / "raw/dataset.json",dict(source_sha=digest(REENCODED),source_public_sha=EXPECTED,flow=flow,splits=output,
        real=real_summary,exposure_files={p:len(v) for p,v in exposure_by_source.items()},
        exposure_compositions=len(set().union(*exposure_by_source.values())),pretraining_exposure="UNKNOWN",
        paired_structural_reference_for_real="UNKNOWN"))
    print("real",real_summary,flush=True)


if __name__=="__main__":
    main()
