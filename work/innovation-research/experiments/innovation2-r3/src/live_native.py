"""Emit the same C2 table on the cold path while running the frozen native checker."""
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"innovation2-wave8/src"))
import native_cpu

load_original=native_cpu.original


def with_live_table(repo,ref):
    grammar,stamps=load_original(repo,ref)
    out=Path(sys.argv[3]).parent
    dest=out/"cold-c2-table.json"
    tmp=dest.with_suffix(".tmp")
    data=dict(stamps=stamps,stoi=grammar.stoi,elements=sorted(grammar.elements),labels=sorted(grammar.labels),
              indices=grammar.indices,headers=sorted(grammar.headers),header_distance=grammar.header_distance,
              header_children={k:sorted(v) for k,v in grammar.header_children.items()})
    tmp.write_text(json.dumps(data,sort_keys=True)+"\n")
    tmp.replace(dest)
    return grammar,stamps


if __name__=="__main__":
    native_cpu.original=with_live_table
    native_cpu.main()
