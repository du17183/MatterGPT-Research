"""Publish the time when the existing CPU proxy has loaded its frozen model."""
from pathlib import Path
from time import perf_counter
import json
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"innovation2-wave2/src"))
import resident_proxy

original_setup=resident_proxy.setup


def setup(script,stage,root,resource):
    started=perf_counter()
    predict=original_setup(script,stage,root,resource)
    mark=root/"ready.json"
    temp=mark.with_suffix(".tmp")
    temp.write_text(json.dumps(dict(stage=stage,started=started,ready=perf_counter()))+"\n")
    temp.replace(mark)
    return predict


if __name__=="__main__":
    resident_proxy.setup=setup
    raise SystemExit(resident_proxy.main())
