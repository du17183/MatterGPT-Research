"""Warm Python/source dependencies while recomputing every D4 result."""
import json
import os
from pathlib import Path
import resource
import sys
import traceback

from resident_worker import request_log


def main():
    selector=Path(sys.argv[1])
    body=compile(selector.read_bytes(),str(selector),"exec")
    cwd=Path.cwd()
    original_path=sys.path.copy()
    for line in sys.stdin:
        command=json.loads(line)
        response=dict(id=command["id"],pid=os.getpid(),returncode=0)
        try:
            with request_log(Path(command["log"])):
                sys.argv=[str(selector),*command["args"]]
                exec(body,{"__file__":str(selector),"__name__":"__main__"})
        except (Exception,SystemExit) as exc:
            response.update(returncode=1,error=str(exc),traceback=traceback.format_exc())
        finally:
            os.chdir(cwd)
            sys.path[:]=original_path
        response["peak_rss_kib"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        print(json.dumps(response),flush=True)
        if response["returncode"]:
            return 1
    return 0


if __name__=="__main__":
    raise SystemExit(main())
