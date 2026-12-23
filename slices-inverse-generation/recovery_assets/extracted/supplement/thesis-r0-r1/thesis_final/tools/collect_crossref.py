"""Record reference metadata from Crossref for reproducible bibliography review."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from urllib.parse import quote
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
DOIS = {
    "slices":"10.1038/s41467-023-42870-7",
    "mattergen":"10.1038/s41586-025-08628-5",
    "crystallm":"10.1038/s41467-024-54639-7",
    "gnome":"10.1038/s41586-023-06735-9",
    "eon":"10.1107/S2053273315022950",
    "mp":"10.1063/1.4812323",
    "pymatgen":"10.1016/j.commatsci.2012.10.028",
    "alignn":"10.1038/s41524-021-00650-1",
    "nequip":"10.1038/s41467-022-29939-5",
    "gfnff":"10.1002/anie.202004239",
    "scipy":"10.1038/s41592-019-0686-2",
    "numpy":"10.1038/s41586-020-2649-2",
    "lbfgsb":"10.1137/0916069",
    "algorithm778":"10.1145/279232.279236",
    "fornberg":"10.1090/S0025-5718-1988-0935077-0",
    "goldberg":"10.1145/103162.103163",
    "reprosum":"10.1145/3389360",
    "ieee754":"10.1109/IEEESTD.2019.8766229",
    "bootstrap":"10.1201/9780429246593",
    "gcd":"10.18653/v1/2023.emnlp-main.674",
    "picard":"10.18653/v1/2021.emnlp-main.779",
    "alexandria":"10.1038/s41597-023-02477-5",
    "cif":"10.1107/S010876739101067X",
}
FIELDS = ("title","author","publisher","type","published-print","published-online","published","container-title","volume","issue","page","article-number","DOI","URL")

def get(item):
    key, doi = item
    url = "https://api.crossref.org/works/"+quote(doi, safe="/")
    request = urllib.request.Request(url, headers={"User-Agent":"Research bibliography verification"})
    try:
        with urllib.request.urlopen(request,timeout=20) as response:
            meta = json.load(response)["message"]
        assert meta["DOI"].lower() == doi.lower()
    except Exception as error:
        return key, {"DOI":doi,"error":str(error),"endpoint":url}
    return key, {k:meta[k] for k in FIELDS if k in meta} | {"endpoint":url}

with ThreadPoolExecutor(6) as workers:
    meta = dict(workers.map(get,DOIS.items()))
out = ROOT/"evidence/Thesis_Crossref_Records.json"
out.write_text(json.dumps(meta,ensure_ascii=False,indent=2)+"\n")
for key, record in meta.items():
    print(key,record.get("title",record.get("error")),record.get("volume"),record.get("page",record.get("article-number")))
