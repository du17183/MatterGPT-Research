"""Validate every proposed P96 result and materialize a shared evaluation inventory."""
from collections import Counter
from pathlib import Path
from time import perf_counter
import argparse

from combo387 import OUT, key, put, read, sha, table


def invariant(r):
    d=r.get("result") or {}
    ks=("x0_sha","x_end_sha","target_sha","bounds_sha","f_end","nit","warnflag","task","materialized_f_values","n_gradient","line_trials")
    return (r["status"],r.get("cif_sha"),d.get("graph_cert_sha256"),r.get("native_forces"),
            d.get("diagnostics",{}).get("geometry"),
            [tuple(x.get(k) for k in ks) for x in r.get("optimizer",[])])


def main():
    from pymatgen.core import Structure
    now=perf_counter()
    result=[]
    provenance={}
    for lane in ("base","repair"):
        jobs=read(OUT/"manifests"/f"{lane}_jobs.json")
        for j in jobs:
            root=OUT/"raw"/lane/key(j["id"])
            by={}
            for arm in ("B1","B6"):
                p=root/arm/"receipt.json"
                if not p.is_file():
                    by[arm]=None
                    continue
                r=read(p)
                by[arm]=r
                if r["status"]!="UNIQUE_CIF" or not r["cif"]:continue
                path=Path(r["cif"])
                assert sha(path)==r["cif_sha"]
                digest=r["cif_sha"]
                if digest not in provenance:
                    f=OUT/"raw/structure_json"/f"{digest}.json"
                    existing=path.with_suffix(".json")
                    obj=Structure.from_dict(read(existing)) if existing.is_file() else Structure.from_file(path)
                    pstart=perf_counter()
                    put(f,obj.as_dict())
                    provenance[digest]=dict(cif=str(path),cif_sha256=digest, structure_json=str(f),
                                            structure_sha256=sha(f),target=j["target"],
                                            materialize_s=perf_counter()-pstart,
                                            composition=obj.composition.get_el_amt_dict())
            x,y=by["B1"],by["B6"]
            result.append(j|dict(lane=lane,matching=bool(x and y and invariant(x)==invariant(y)),arm=by))
    put(OUT/"raw/stocks.json",result)
    put(OUT/"raw/property_jobs.json",provenance)
    table(OUT/"P388_BC_combination/P388_P96_Equivalence.csv",
          [dict(id=x["id"],scope=x["lane"],target=x["target"],strict=x["matching"],
                **{f"{a}_{k}":x["arm"][a].get(k) if x["arm"][a] else None
                   for a in ("B1","B6") for k in ("wall_s","cpu_s","status","cif_sha")}) for x in result])
    print(len(result),len(provenance),Counter(x["matching"] for x in result),"stock_wall_s",perf_counter()-now)


if __name__=="__main__":
    main()
