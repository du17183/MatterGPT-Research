"""Export raw and canonical periodic edges with hash links on every selected source row."""
import gzip
import io
import json
import time
from edges123 import ROOT, digest, effective, full, jsonl, normalized, save

def main():
    start=time.perf_counter()
    candidates=(("I01_requests",jsonl(ROOT/"data/i01_index.jsonl")),("P120",full()))
    counts={}
    with (ROOT/"data/all_raw_and_canonical_edges.jsonl.gz").open("xb") as stream:
        with gzip.GzipFile(fileobj=stream,mode="wb",mtime=0,filename="") as g:
            with io.TextIOWrapper(g,encoding="utf-8") as f:
                for name,data in candidates:
                    counts[name]=len(data)
                    for r in data:
                        f.write(json.dumps(dict(scope=name,id=r["id"],group=r["group"],fold=r["fold"],
                          cif_sha=r["cif_sha"],raw=r["raw"],raw_sha=digest(r["raw"]),atoms=r["symbols"],
                          raw_edges=r["raw_edges"],normalized=normalized(r["raw_edges"]),
                          normalized_effective=effective(r["raw_edges"])),
                          ensure_ascii=False,separators=(",",":"))+"\n")
    save(ROOT/"data/edge_archive_receipt.json",dict(counts=counts,wall_s=time.perf_counter()-start))
if __name__=="__main__":main()
