"""Cross-relaxation reference matching and compound pre-ranking on real structures."""
from argparse import ArgumentParser
from collections import defaultdict
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys
from time import perf_counter
import warnings

import numpy as np
from pymatgen.analysis.structure_matcher import StructureMatcher
from pymatgen.core import Structure


def write(path,rows):
    with path.open("w") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n");w.writeheader();w.writerows(rows)


def ranked_match(s, population, indices, sm):
    t=perf_counter()
    for n,i in enumerate(indices,start=1):
        q=population[i]
        if sm.fit(s,q) and sm.fit(q,s):
            return n,True,perf_counter()-t
    return len(indices),False,perf_counter()-t


def main():
    p=ArgumentParser()
    for n in ("wave","reference","out"):
        p.add_argument(n,type=Path)
    a=p.parse_args()
    a.out.mkdir(parents=True)
    earlier=a.wave.parent/"innovation2-search50"
    sys.path.insert(0,str(earlier/"src"))
    from quality_reference import comp_key
    from pdd_reference import emd,pdd
    from novelty_metrics import contact_graph,ged_label
    warnings.filterwarnings("ignore",message="Issues encountered while parsing CIF")
    groups=defaultdict(list)
    for row in json.loads(a.reference.read_bytes()):
        s=Structure.from_str(row["cif"],fmt="cif")
        groups[comp_key(s.composition)].append(s)
    sm=StructureMatcher(ltol=.2,stol=.3,angle_tol=5,primitive_cell=True)
    endpoints=[]
    for f in sorted((earlier/"raw/028-041-048-geometry").glob("pool*/[A-Z]*.json")):
        s=Structure.from_dict(json.loads(f.read_bytes()))
        comp=comp_key(s.composition)
        if len(s)>50:
            continue
        count,found,wall=ranked_match(s,groups.get(comp,[]),range(len(groups.get(comp,[]))),sm)
        endpoints.append(dict(case=f.parent.name,geometry_arm=f.stem,composition=s.composition.reduced_formula,
                              compared_references=count,local_match=found,matcher_wall_s=wall))
    write(a.out/"090_post_relax_reference.csv",endpoints)
    seen={}
    cached=[]
    for pool in sorted(a.wave.glob("raw/101-live-*-stream-d4-warm/pool_*")):
        work=pool/"evaluation/work/endpoint_records.json"
        for row in json.loads(work.read_bytes()):
            geo=row["geometry"]
            if not geo["valid"]:
                continue
            f=Path(geo["structure_json"])
            sha=sha256(f.read_bytes()).hexdigest()
            assert sha==geo["structure_sha256"]
            hit=sha in seen
            if not hit:
                s=Structure.from_dict(json.loads(f.read_bytes()))
                baseline=groups.get(comp_key(s.composition),[])
                seen[sha]=ranked_match(s,baseline,range(len(baseline)),sm)
            count,found,_=seen[sha]
            cached.append(dict(run=pool.parent.name,pool=pool.name,case=row["row_id"],structure_sha256=sha,
                               reusable_result=hit,reused_exact_calls=count if hit else 0,
                               exact_comp_refs=count,local_match=found))
    write(a.out/"091_cross_pool_identity.csv",cached)
    rank=[]
    for k,pop in groups.items():
        if len(pop)<2 or max(map(len,pop))>28:
            continue
        vec=[pdd(x,12) for x in pop]
        labels=[ged_label(contact_graph(x)) for x in pop]
        for other,x in enumerate(pop):
            shifted=x.copy()
            shifted.translate_sites(list(range(len(x))),[.312,-.151,.29],frac_coords=True)
            tick=perf_counter()
            pp=pdd(shifted,12)
            label=ged_label(contact_graph(shifted))
            distance=[emd(pp,v) for v in vec]
            joint=sorted(range(len(pop)),key=lambda i:(labels[i]!=label,distance[i],i))
            solo=np.argsort(distance,kind="stable").tolist()
            feature_s=perf_counter()-tick
            ords=(("full",list(range(len(pop)))),("PDD",solo),("PDD+contact",joint))
            for method,order in ords:
                checks,found,wall=ranked_match(shifted,pop,order,sm)
                assert found
                rank.append(dict(comp=str(k),query=other,reference_count=len(pop),method=method,exact_calls=checks,
                                 positive_found=found,feature_calculation_joint_s=feature_s,matcher_s=wall))
    write(a.out/"092_joint_ranking.csv",rank)
    (a.out/"scope.json").write_text(json.dumps(dict(reference_sha256=sha256(a.reference.read_bytes()).hexdigest(),
        local_reference_count=sum(map(len,groups.values())),labels="local reference only; no assertion of generally new or thermodynamic stability",
        backlog="90 uses already-run frozen-potential arms, 91 exact cross-run SHA replay, 92 translated controls and an exhaustive matcher fallback"),
        indent=2)+"\n")


if __name__=="__main__":
    main()
