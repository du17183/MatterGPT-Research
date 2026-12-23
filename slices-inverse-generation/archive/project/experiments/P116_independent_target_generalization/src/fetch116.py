"""Capture a bounded, frozen external target panel from the public OPTIMADE route."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import json
import subprocess
import sys
from urllib.parse import urlencode

ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/"data/source"
DEST.mkdir(exist_ok=True)
base="https://alexandria.icams.rub.de/pbe/v1/structures"
rule="nsites >= 2 AND nsites <= 20 AND nperiodic_dimensions = 3 AND nelements >= 2 AND nelements <= 4 AND _alexandria_formation_energy_per_atom >= -2.25 AND _alexandria_formation_energy_per_atom <= -0.30 AND _alexandria_band_gap >= 0 AND _alexandria_band_gap <= 3.5"

def fetch(i):
    path=DEST/f"page_{i:03d}.json"
    url=base+"?"+urlencode(dict(filter=rule,page_limit=128,page_offset=128*i))
    receipt=path.with_suffix(".receipt.json")
    tmp=path.with_suffix(".partial")
    with path.with_suffix(".stderr").open("x") as log:
        r=subprocess.run(["curl","--proto","=https","--max-time","110","--retry","1","--silent","--show-error","--fail",
                          "--write-out","%{http_code} %{size_download} %{time_total}","--dump-header",str(path.with_suffix(".headers")),
                          "--output",str(tmp),url],stdout=subprocess.PIPE,stderr=log,text=True)
    out=dict(url=url,curl_exit=r.returncode,transfer=r.stdout)
    if r.returncode==0:
        body=tmp.read_bytes()
        j=json.loads(body)
        assert not j.get("errors") and j["meta"]["provider"]["prefix"]=="alexandria" and len(j["data"])<=128
        tmp.rename(path)
        out|=dict(rows=len(j["data"]),sha256=sha256(body).hexdigest(),api_version=j["meta"]["api_version"],response_timestamp=j["meta"]["time_stamp"])
    receipt.write_text(json.dumps(out,indent=2)+"\n")
    print(i,out.get("rows"),out["transfer"],flush=True)
    return r.returncode

if __name__=="__main__":
    start,end=map(int,sys.argv[1:])
    assert start in {0,8,16,24} and end==start+8
    with ThreadPoolExecutor(max_workers=4) as pool:
        results=list(pool.map(fetch,range(start,end)))
    if any(results):
        raise SystemExit("At least one page failed; preserve all data and assess available pages.")
