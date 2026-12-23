"""Collect byte-verified successful D01 geometry for the frozen quality backends."""
from pathlib import Path
from p400_common import OUT,key,put,read,sha

def main():
    from pymatgen.core import Structure
    j=read(OUT/"manifests/c_rebuild_jobs.json")
    work={}
    for r in j:
        p=OUT/"raw/p398"/key(r["id"])/"legacy_native/receipt.json"
        q=read(p)
        if q["status"]!="UNIQUE_CIF":continue
        cif=Path(q["cif"])
        assert sha(cif)==q["cif_sha"]
        digest=q["cif_sha"]
        if digest in work:continue
        fp=OUT/"raw/c_structure_json"/f"{digest}.json"
        d=cif.with_suffix(".json")
        st=Structure.from_dict(read(d)) if d.is_file() else Structure.from_file(cif)
        put(fp,st.as_dict())
        work[digest]=dict(cif=str(cif),cif_sha256=digest,structure_json=str(fp),structure_sha256=sha(fp),target=r["target"])
    put(OUT/"raw/property_jobs.json",work)
    print("D01 evaluator inventory",len(work))


if __name__=="__main__":
    main()
