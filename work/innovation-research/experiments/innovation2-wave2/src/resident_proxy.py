"""Load one frozen proxy model per interpreter and evaluate SHA-addressed structures."""
import importlib.util
import json
import os
from pathlib import Path
import sys
from time import perf_counter
from types import SimpleNamespace
import traceback


def setup(script, stage, root, resource):
    spec=importlib.util.spec_from_file_location("frozen_proxy_driver",script)
    frozen=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(frozen)
    run=SimpleNamespace(output=root,upstream=Path(resource["upstream"]),model_l=Path(resource["model_l"]),
                        evaluators=Path(resource["evaluators"]))
    pipe={}
    def retain(out,label,predict):
        assert label==stage
        pipe["predict"]=predict
    frozen.predictions=retain
    getattr(frozen,stage)(run)
    return pipe["predict"]


def main():
    stage,script,root,log=sys.argv[1:]
    control=os.fdopen(os.dup(1),"w",buffering=1)
    with open(log,"ab") as sink:
        os.dup2(sink.fileno(),1)
        os.dup2(sink.fileno(),2)
        try:
            resource=json.loads(sys.stdin.readline())
            predict=setup(Path(script),stage,Path(root),resource)
            for line in sys.stdin:
                item=json.loads(line)
                begin=perf_counter()
                response=predict(item["geometry"])
                response["wall_s"]=perf_counter()-begin
                control.write(json.dumps(dict(id=item["id"],data=response),allow_nan=False)+"\n")
        except Exception as exc:
            traceback.print_exc()
            control.write(json.dumps(dict(error=str(exc)))+"\n")
            return 1
    return 0


if __name__=="__main__":
    raise SystemExit(main())
