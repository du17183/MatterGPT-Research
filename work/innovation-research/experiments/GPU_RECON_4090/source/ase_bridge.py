"""Bridge the verified Py3.10 geometry environment to TorchSim's Py3.12 environment."""
import argparse
import csv
import json
from pathlib import Path
import sys
from ase.io import read, write

p=argparse.ArgumentParser()
p.add_argument("mode", choices=("prepare","match"))
for name in ("upstream","inputs","output"):
    p.add_argument(name,type=Path)
p.add_argument("--maximum",type=int,default=64)
a=p.parse_args()
sys.path.insert(0,str(a.upstream/"src"))
from pymatgen.analysis.structure_matcher import StructureMatcher
from pymatgen.core import Structure
from pymatgen.io.ase import AseAtomsAdaptor
from slices.relax_backends import preoptimize

if a.mode=="prepare":
    a.output.mkdir(parents=True,exist_ok=False)
    files=sorted(a.inputs.glob("pool_*/draw-*/before_relax.json"))
    for path in files[:a.maximum]:
        key=path.parent.parent.name+"__"+path.parent.name
        structure=Structure.from_dict(json.loads(path.read_bytes()))
        optimized,receipt=preoptimize(structure)
        atoms=AseAtomsAdaptor.get_atoms(optimized)
        write(a.output/(key+".traj"),atoms)
        (a.output/(key+".json")).write_text(json.dumps(dict(source=str(path),applied=receipt["applied"]))+"\n")
else:
    matcher=StructureMatcher(ltol=.2,stol=.3,angle_tol=5)
    loosest=StructureMatcher(ltol=.3,stol=.5,angle_tol=10)
    refs={path.stem:AseAtomsAdaptor.get_structure(read(path)) for path in (a.inputs/"cifs/cpu_bfgs_1").glob("*.traj")}
    rows=[]
    for path in sorted((a.inputs/"cifs").glob("*/*.traj")):
        if path.stem not in refs:
            continue
        structure=AseAtomsAdaptor.get_structure(read(path))
        before=refs[path.stem]
        rows.append(dict(mode=path.parent.name,case=path.stem,match=matcher.fit(before,structure),
                         match_loose=loosest.fit(before,structure),volume_rel=abs(before.volume-structure.volume)/before.volume))
    with a.output.open("w") as stream:
        w=csv.DictWriter(stream,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
