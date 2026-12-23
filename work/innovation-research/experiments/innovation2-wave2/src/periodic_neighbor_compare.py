"""Periodic neighbor representation and dtype audit on real P96 snapshots."""
from argparse import ArgumentParser
from collections import Counter
import csv
import json
from pathlib import Path
from time import perf_counter

from ase.neighborlist import primitive_neighbor_list
import numpy as np
from pymatgen.core import Structure
from pymatgen.io.ase import AseAtomsAdaptor


def pymatgen_edges(st,radius):
    a,b,shift,length=st.get_neighbor_list(radius)
    return Counter((int(i),int(j),tuple(map(int,v))) for i,j,v,d in zip(a,b,shift,length,strict=True) if d<radius)


def ase_edges(at,radius):
    a,b,s=primitive_neighbor_list("ijS",at.pbc,at.cell,at.get_positions(),radius,self_interaction=False)
    return Counter((int(i),int(j),tuple(map(int,x))) for i,j,x in zip(a,b,s,strict=True))


def main():
    p=ArgumentParser()
    p.add_argument("snapshots",type=Path)
    p.add_argument("out",type=Path)
    a=p.parse_args();a.out.mkdir(parents=True)
    rows=[]
    for folder in sorted(a.snapshots.glob("pool_*")):
        for f in sorted(folder.glob("draw-*/before_relax.json"))[:8]:
            st=Structure.from_dict(json.loads(f.read_bytes()))
            at=AseAtomsAdaptor.get_atoms(st)
            for radius in (4.5,6.):
                t=perf_counter()
                gold=pymatgen_edges(st,radius)
                ref=perf_counter()-t
                for dtype in (np.float64,np.float32):
                    b=at.copy()
                    b.set_cell(np.array(at.cell,dtype=dtype))
                    b.set_positions(np.array(at.positions,dtype=dtype))
                    t=perf_counter()
                    answer=ase_edges(b,radius)
                    rows.append(dict(pool=folder.name,snapshot=f.parent.name,dtype=np.dtype(dtype).name,
                        n_sites=len(at),cutoff=radius,expected_edges=sum(gold.values()),observed_edges=sum(answer.values()),
                        missing=sum((gold-answer).values()),extra=sum((answer-gold).values()),
                        ase_s=perf_counter()-t,pymatgen_s=ref))
    with (a.out/"070_neighbor_edges.csv").open("w") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n");w.writeheader();w.writerows(rows)
    (a.out/"scope.json").write_text(json.dumps(dict(comparison="actual ASE and pymatgen periodic neighbor lists",
        precision="float32 case quantizes input positions and cell then uses the same numerical boundary kernel",
        excludes="GPU layer replay, changes to NequIP runtime, and complete P96 effect"),indent=2)+"\n")


if __name__=="__main__":
    main()
