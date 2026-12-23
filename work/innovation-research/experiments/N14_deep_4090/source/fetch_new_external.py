"""Download public coordinates for a fresh confirmation identity pool."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.parse import urlencode
import hashlib
import json
import sys

root=Path(sys.argv[1])
items=[
    ("mc3d","https://optimade.materialscloud.org/main/mc3d-pbe-v1/v1/structures"),
    ("mp","https://optimade.materialsproject.org/v1/structures"),
]
def fetch(pair):
    name,base=pair
    data=[]
    receipts=[]
    first=None
    for offset in (350,650):
        parameters={"filter":"nsites>=3 AND nsites<=16 AND nelements=3","page_limit":300,
                    "sort":"-last_modified","page_offset":offset}
        url=base+"?"+urlencode(parameters)
        with urlopen(Request(url,headers={"User-Agent":"MatterGPT N14 numerical reproducibility project"}),timeout=40) as response:
            body=response.read()
        filename=f"{name}_page{offset}.json"
        result=json.loads(body)
        assert result["data"]
        (root/filename).write_bytes(body)
        data+=result["data"]
        first=first or result["meta"]
        receipts.append(dict(file=filename,records=len(result["data"]),url=url,sha256=hashlib.sha256(body).hexdigest(),
                             api_version=result["meta"]["api_version"]))
    (root/f"{name}_optimade_response.json").write_text(json.dumps(dict(data=data,meta=first,requests=receipts))+"\n")
    return receipts

with ThreadPoolExecutor(2) as t:
    for r in t.map(fetch,items):
        print(json.dumps(r),flush=True)
