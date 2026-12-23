"""Expose model readiness from the unchanged device graph generator."""
import json
from pathlib import Path
from time import perf_counter
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"innovation2-wave5/src"))
import device_graph

original=device_graph.model_env


def measured(*args,**kwargs):
    result=original(*args,**kwargs)
    mark=Path(sys.argv[4])/"model_ready.json"
    temp=mark.with_suffix(".tmp")
    temp.write_text(json.dumps(dict(ready=perf_counter()))+"\n")
    temp.replace(mark)
    return result


if __name__=="__main__":
    device_graph.model_env=measured
    device_graph.main()
