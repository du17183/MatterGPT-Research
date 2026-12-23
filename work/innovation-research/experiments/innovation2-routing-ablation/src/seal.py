"""Make execution panels from fresh JARVIS-DFT compositions before timing."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from random import Random
import sys
from zipfile import ZipFile

from pymatgen.core import Structure
from pymatgen.symmetry.analyzer import SpacegroupAnalyzer

WAVE = Path(__file__).resolve().parents[1]
EXPERIMENTS = WAVE.parent
sys.path.insert(0, str(WAVE.parents[3] / "slices-inverse-generation/local_runs/run-fetch-resumed/assets/SLICES-v4.0.2/src"))
from slices.core import SLICES
sys.path.insert(0, str(EXPERIMENTS / "innovation2-wave8/src"))
from rosters import eligible, key, table

LAYOUT = {name: [2, 4, 2] for name in ("g", "h", "i", "a", "b", "c", "d", "e", "f")}
URL = "https://ndownloader.figshare.com/files/29204826"
PARSER = None


def convert(record):
    global PARSER
    if PARSER is None:
        PARSER = SLICES(relax_model="none")
    atoms = record["atoms"]
    structure = Structure(atoms["lattice_mat"], atoms["elements"], atoms["coords"],
                          coords_are_cartesian=atoms["cartesian"])
    try:
        raw = PARSER.structure2SLICES(structure)
        phase = SpacegroupAnalyzer(structure, symprec=.01).get_crystal_system()
    except (ValueError, RuntimeError, ArithmeticError, LookupError):
        return None
    species = set(atoms["elements"])
    return dict(structure_group=record["jid"], composition=" ".join(sorted(species)),
                property=float(record["formation_energy_peratom"]), phase=phase,
                gap=float(record["optb88vdw_bandgap"]), raw=raw, split="jarvis-dft-3d-2021")


def main():
    ref = Path(sys.argv[1])
    splits = ref / "recovery_assets/restored/data/splits"
    vocab = json.loads((EXPERIMENTS/"innovation2-wave8/config/c2-snapshot.json").read_bytes())["stoi"]
    seen = {key(row["SLICES"]) for name in ("train", "test", "val") for row in table(splits/f"{name}.csv")}
    for path in EXPERIMENTS.glob("innovation2-*/config/*.json"):
        if path.parent == WAVE/"config" and path.stem in {f"roster-{name}" for name in LAYOUT}:
            continue
        values = json.loads(path.read_bytes())
        if isinstance(values, list):
            seen.update(key(x["raw"]) for x in values if isinstance(x, dict) and isinstance(x.get("raw"), str))
    excluded = len(seen)
    archive = WAVE / "data/jarvis-dft-3d-2021.zip"
    with ZipFile(archive) as data, data.open("jdft_3d-8-18-2021.json") as raw:
        records = json.load(raw)
    rng = Random(26510297)
    rng.shuffle(records)
    needed = {size: sum(budget[size-2] for budget in LAYOUT.values()) for size in range(2,5)}
    wanted = []
    counts = Counter()
    for record in records:
        elements = record["atoms"]["elements"]
        size = len(set(elements))
        if size not in needed or counts[size] >= 12*needed[size]:
            continue
        energy, gap = record["formation_energy_peratom"], record["optb88vdw_bandgap"]
        if not (2 <= len(elements) <= 32 and isinstance(gap, (float, int)) and 0 <= gap <= 6
                and isinstance(energy, (float, int)) and -3.5 < energy < .25
                and set(elements) <= vocab.keys()):
            continue
        compound = key(" ".join(elements))
        if compound in seen:
            continue
        seen.add(compound)
        counts[size] += 1
        wanted.append(record)

    pools = {size: [] for size in needed}
    with ProcessPoolExecutor(max_workers=2) as worker:
        for row in worker.map(convert, wanted):
            if row is None or not eligible(row) or not set(row["raw"].split()) <= vocab.keys():
                continue
            size = len(key(row["raw"]))
            if len(pools[size]) < needed[size]:
                pools[size].append(row)
    assert {size: len(vals) for size, vals in pools.items()} == needed, (needed, {k:len(v) for k,v in pools.items()})
    all_rows = []
    seals = {}
    for name, settings in LAYOUT.items():
        output = []
        for size, n in zip(needed, settings, strict=True):
            output.extend(pools[size][:n])
            del pools[size][:n]
        rng.shuffle(output)
        all_rows.extend(output)
        path = WAVE/"config"/f"roster-{name}.json"
        content = json.dumps(output, indent=2)+"\n"
        if path.is_file():
            assert path.read_text() == content, path
        else:
            path.write_text(content)
        seals[name] = dict(n=len(output), sha256=sha256(path.read_bytes()).hexdigest())
    assert len({key(r["raw"]) for r in all_rows}) == len(all_rows)
    (WAVE/"config/external-seal.json").write_text(json.dumps(dict(source=URL,
        source_sha256=sha256(archive.read_bytes()).hexdigest(), records=len(records), seed=26510297,
        exclusions=excluded, unique_after_encoding=len(all_rows), panels=seals,
        previous_reduced_compositions_excluded=True, observations_used=False,
        is_auditable_training_overlap_only_for_restored_splits=True,
        split_hash={p.name: sha256(p.read_bytes()).hexdigest() for p in sorted(splits.glob("*.csv"))},
    ), indent=2)+"\n")


if __name__ == "__main__":
    main()
