"""Lock an external geometry-only evaluation cohort before any solver evaluation."""
from collections import Counter, defaultdict
from hashlib import sha256
from math import gcd
from pathlib import Path
import csv
import json
import random
import re
import sys

from pymatgen.analysis.structure_matcher import StructureMatcher
from pymatgen.core import Composition, Element, Structure
import networkx as nx

repo,out,upstream,prior=map(Path,sys.argv[1:])
sys.path.insert(0,str(upstream/"src"))
from slices.core import SLICES

elements={e.symbol for e in Element}
sha=lambda s: sha256(s.encode()).hexdigest()
def key(atoms):
    counts=Counter(atoms)
    divisor=gcd(*counts.values())
    return " ".join(f"{e}:{v//divisor}" for e,v in sorted(counts.items()))

def symbols(tokens):
    start=next(i for i,t in enumerate(tokens) if t in elements)
    stop=next((i for i in range(start,len(tokens)) if tokens[i] not in elements),len(tokens))
    return tokens[start:stop],tokens[stop:]

def family(atoms,tail):
    count=Counter(atoms)
    graph=nx.Graph()
    graph.add_nodes_from((i,{"n":str(count[s])}) for i,s in enumerate(atoms))
    mult=Counter(tuple(sorted((int(i),int(j)))) for i,j in zip(tail[::3],tail[1::3]))
    graph.add_edges_from((i,j,{"n":str(n)}) for (i,j),n in mult.items())
    return nx.weisfeiler_lehman_graph_hash(graph,node_attr="n",edge_attr="n")
def anon_key(st):
    amounts=[int(n) for n in st.composition.get_el_amt_dict().values()]
    divisor=gcd(*amounts)
    return tuple(sorted(n//divisor for n in amounts))

data=repo/"recovery_assets/restored/data"
manifest=list(csv.DictReader((prior/"Data_Split_Overlap_Audit.csv").open()))
past={r["composition"] for r in manifest}
known_family={r["screening_family"] for r in manifest}
previous=json.loads((prior/"confirmation/external_geometry_queue.local.json").read_text())
for row in previous:
    past.add(row["composition"])
    known_family.add(row["quotient_family"])
fresh=json.loads((out/"datasets/all_development.local.json").read_text())
for row in fresh:
    past.add(row["composition"])
    known_family.add(row["quotient_family"])
formal_file=prior/"datasets/historical_formal_composition_hashes.json"
formal_hashes=set(json.loads(formal_file.read_text()))
alex=data/"raw/alex_crystalnn_bandgap_nonmetal_shuffled.csv"
with alex.open() as fp:
    for raw,_ in csv.reader(fp):
        # Headerless documented subset of author band-gap data. Chemical identities
        # only. Its row-to-CIF map is absent, so anonymous equivalence cannot be certified.
        atoms,_=symbols(raw.strip().split())
        past.add(key(atoms))
reference=defaultdict(list)
for n, item in enumerate(json.loads((data/"raw/cifs_filtered.json").read_text())):
    try:
        s=Structure.from_str(item["cif"],fmt="cif")
        reference[anon_key(s)].append(s)
    except (ValueError,IndexError):
        print("historical CIF parser failure",n,flush=True)

random.seed(20261211)
sources={}
raw_rows=[]
for provider in ("mc3d","mp"):
    file=out/"datasets/external"/f"{provider}_optimade_response.json"
    if not file.exists():
        continue
    raw=file.read_bytes()
    dataset=json.loads(raw)
    sources[provider]=dict(path=file.name,sha256=sha256(raw).hexdigest(),api_version=dataset["meta"]["api_version"],
                           retrieved=dataset["meta"].get("query",{}),rows=len(dataset["data"]))
    raw_rows.extend((provider,r) for r in dataset["data"])
assert raw_rows
dec=SLICES(graph_method="econnn",relax_model="none")
matcher=StructureMatcher(ltol=.2,stol=.3,angle_tol=5,primitive_cell=True,scale=True,attempt_supercell=False)
accepted=[]
receipts=[]
candidate_groups=set()
candidate_compositions=set()
for provider,entry in sorted(raw_rows,key=lambda r:sha(f"locked-466-new:{r[0]}:{r[1]['id']}")):
    fields=entry["attributes"]
    if fields.get("structure_features"):
        continue
    species={r["name"]:r for r in fields["species"]}
    element_sites=[species[name] for name in fields["species_at_sites"]]
    if any(x["concentration"]!=[1.0] or len(x["chemical_symbols"])!=1 for x in element_sites):
        continue
    atoms=[x["chemical_symbols"][0] for x in element_sites]
    if not set(atoms)<=elements:
        continue
    composition=key(atoms)
    receipt=dict(provider=provider,id=entry["id"],composition=composition,quotient_family="",reason="",assigned="")
    receipts.append(receipt)
    if composition in past or sha(composition) in formal_hashes:
        receipt["reason"]="RECOVERED_COMPOSITION_OR_FORMAL_ROSTER"
        continue
    if composition in candidate_compositions:
        receipt["reason"]="EXTERNAL_COMPOSITION_DUPLICATE"
        continue
    s=Structure(fields["lattice_vectors"],atoms,fields["cartesian_site_positions"],coords_are_cartesian=True)
    try:
        s=s.get_primitive_structure()
        raw=" ".join(dec.structure2SLICES(s,strategy=4).split())
        graph_atoms,tail=symbols(raw.split())
        screen=family(graph_atoms,tail)
        receipt["quotient_family"]=screen
        if screen in known_family or screen in candidate_groups:
            receipt["reason"]="QUOTIENT_FAMILY_OVERLAP"
            continue
        if not 3<=len(graph_atoms)<=16 or not dec.check_SLICES(raw,strategy=4,dupli_check=False):
            receipt["reason"]="SLICES_SOURCE_INVALID"
            continue
        candidates=reference[anon_key(s)]
        if any(matcher.fit_anonymous(s,r) for r in candidates):
            receipt["reason"]="PROJECT_ANONYMOUS_STRUCTURE_MATCH"
            continue
    except (ValueError,RuntimeError,AttributeError,TypeError,ArithmeticError,IndexError,KeyError) as err:
        receipt["reason"]=type(err).__name__
        continue
    candidate_compositions.add(composition)
    candidate_groups.add(screen)
    reference[anon_key(s)].append(s)
    receipt["reason"]="PASSED_AVAILABLE_COMPOSITION_AND_FAMILY_SCREEN"
    receipt["assigned"]="D_confirm_reservoir"
    accepted.append(dict(request_id=f"ext-{provider}-{entry['id']}",status="EOS",native_parse=True,slices=raw,
                         composition=composition,quotient_family=screen,
                         source_date=fields.get("last_modified"),split="D_confirm",structure_sha256=sha(s.to(fmt="cif")),
                         reconstruction_seed=46620261211%2**32+len(accepted)))
    if len(accepted)>=96:
        break
with (out/"datasets/external/External_Geometry_Admissions.csv").open("w") as f:
    w=csv.DictWriter(f,list(receipts[0]))
    w.writeheader()
    w.writerows(receipts)
receipt=dict(sources=sources,accepted=len(accepted),scanned=len(receipts),exclusions=dict(Counter(x["reason"] for x in receipts)),
             limitations=["Author full Alex-20 unavailable. Recovered Alex band-gap subset screened by composition only.",
                          "Complete historical family membership is unavailable. Anonymous StructureMatcher covers all readable project source CIFs and admitted external cases.",
                          "External rows are sources of crystal graphs for a geometry-only evaluation; no generative property targets."])
(out/"datasets/external/admission_summary.json").write_text(json.dumps(receipt,indent=2)+"\n")
target=out/"confirmation/external_geometry_reservoir.local.json"
with target.open("x") as f:
    f.write(json.dumps(accepted,indent=2)+"\n")
(out/"confirmation/external_geometry_reservoir.sha256").write_text(f"{sha256(target.read_bytes()).hexdigest()}  {target.name}\n")
print(json.dumps(receipt,indent=2),flush=True)
