"""Evaluate text with precisely the frozen SLICES native validity function."""
import json
import os
from pathlib import Path
import sys
from time import perf_counter

from grammar_snapshot import original


def main():
    _,repo,ref,ready=map(Path,sys.argv)
    control=os.fdopen(os.dup(1),"w",buffering=1)
    os.dup2(2,1)
    g,stamps=original(repo,ref)
    temp=ready.with_suffix(".tmp")
    temp.write_text(json.dumps(dict(pid=os.getpid(),ready=perf_counter(),stamps=stamps))+"\n")
    temp.replace(ready)
    for raw in sys.stdin:
        request=json.loads(raw)
        flags=[g.native(text) for text in request["texts"]]
        control.write(json.dumps(dict(id=request["id"],flags=flags))+"\n")
    control.close()


if __name__=="__main__":
    main()
