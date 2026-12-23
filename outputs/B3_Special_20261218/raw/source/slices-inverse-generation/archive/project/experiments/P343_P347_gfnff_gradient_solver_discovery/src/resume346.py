"""Retry the single unstarted block after a worker died before ready."""
from endpoint346 import OUT,ROOT,Worker,ARMS
from common import jd
def main():
    data=jd(ROOT/"manifests/p346_endpoint_roster.json")
    for r in data:
        path=OUT/"cases"/r["case_id"]
        rows=[(path/a/"receipt.json").is_file() for a in ARMS]
        if all(rows):continue
        if any(rows) or path.exists():
            raise RuntimeError("Partial started structure, do not overwrite")
        with Worker(OUT/"workers"/"recover_unstarted") as runner:
            runner.run_case(r)
if __name__=="__main__":main()
