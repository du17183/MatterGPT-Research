"""Verify final admitted within-group CIF identities and ambiguous E3 matches."""
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations
import warnings

from core158 import SEC, EXP, identity, csv_rows, save, table
from structures26 import molecule, comparator, pair


def group(item):
    warnings.filterwarnings("ignore",module="pymatgen")
    c,rows=item
    loaded=[(r,molecule(r["cif"])) for r in rows]
    m=comparator()
    for (a,v),(b,w) in combinations(loaded,2):
        yield_row=(a["id"],b["id"],pair(m,v,w))
        yield yield_row


def collect(item):
    return list(group(item))


if __name__=="__main__":
    s=SEC[154]
    rows=list(csv_rows(s/"Independent_Exact_Manifest.csv"))
    cache={p:list(csv_rows(EXP.parent/p)) for p in {r["source"] for r in rows}}
    groups=defaultdict(list)
    for r in rows:
        cif=cache[r["source"]][int(r["source_row"])]["cif"]
        assert identity(cif)==r["cif_sha"]
        groups[r["comp"]].append(r|{"cif":cif})
    results=[]
    with ProcessPoolExecutor(max_workers=14) as pool:
        for z in pool.map(collect,groups.items(),chunksize=3):
            results.extend(dict(id_a=i,id_b=j,e3_status=state) for i,j,state in z)
    cnt=Counter(x["e3_status"] for x in results)
    assert not cnt["MATCH"]
    table(s/"Within_Group_Bidirectional_E3.csv",results)
    save(s/"Within_Group_Bidirectional_E3.json",dict(compositions=len(groups),checks=len(results),outcomes=cnt))
    print(cnt,flush=True)
