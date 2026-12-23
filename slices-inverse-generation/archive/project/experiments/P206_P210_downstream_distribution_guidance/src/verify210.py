"""Confirm cross-arm matching, upstream checksums and retained failures."""
from collections import Counter,defaultdict
from itertools import combinations
from pathlib import Path
import csv,json
import numpy as np
from data189 import dump,write_csv,sha
from paths206 import D,R,REPORT,P195
from stats200 import lines,composition_key
from conditional import PMD

def read(path):return json.loads(path.read_text())
root=D/"p208_guidance"
plans={p["target"]:p for p in read(root/"selection_lock.json")}
actual={p["proposal_id"]:p for p in lines(root/"shared_topology.jsonl")}
raw=lines(root/"raw.jsonl")
e=read(root/"evaluation/work/endpoint_records.json")
rece=read(root/"generation_receipt.json")
assert sha(root/"raw.jsonl")==rece["output_sha"]
assert sha(root/"selection_lock.json")==rece["selection_sha"]
assert len(plans)==16 and len(raw)==len(e)==1024 and len({p["row_id"] for p in e})==1024
assert len(actual)==rece["matched_candidates"]==len({r["proposal_id"] for r in raw})
perf=[]
scopes=defaultdict(list)
kinds=defaultdict(Counter)
for p in e:
    arm=p["arm"]; target=p["comp_group"]; idx=p["draw_index"]
    assert plans[target]["selected"][arm][idx]==p["source_bank_idx"]
    x=actual[p["proposal_id"]]
    assert p["sample_seed"]==x["sample_seed"] if "sample_seed" in p else p["sampling_seed"]==x["sampling_seed"]
    assert all(p[key]==x[key] for key in ("slices","atom_symbols","raw_slices","reconstruction_seed","condition","reference_gap","checkpoint_sha"))
    assert p["known_atoms"] is None and p["target_system"]=="UNKNOWN"
    g=p["geometry"]
    if g["valid"]:
        assert sha(Path(g["cif"]))==g["cif_sha256"]
        assert sha(Path(g["structure_json"]))==g["structure_sha256"]
    scopes[arm,target].append(p)
    kinds[arm][g["status"]]+=1
s=read(D/"source_identity.json")
assert all(sha(Path(f))==v for f,v in s.items())
p206=read(D/"union_dataset.json")
assert len(p206)==1024 and all(p["R"] or (p["E"] is None and p["B"] is None) for p in p206)
for tag in ("history","union"):
    i=read(R/"models"/tag/"identity.json")
    assert sha(D/f"{tag}_dataset.json")==i["data_sha"]
    assert all(sha(R/q["file"])==q["sha"] for q in i["selected"])
assert not {q["target_id"] for q in p206}&set(plans)
sym=read(PMD/"domain.json")["elements"]
arr=np.load(PMD/"channels.npz")["atoms"]
tr=np.load(P195/"data/labels.npz")["Train"]
A={composition_key([sym[int(c)-1] for c in arr[i] if c],True) for i in tr}
elements={s for x in A for s,_ in x}
pools={a["target_id"]:a for a in read(root/"pools.json")}
div=[]
agg=defaultdict(list)
for (arm,t),r in scopes.items():
    v=set(c for q in r for c in q["atom_symbols"])
    nn=Counter(composition_key(q["atom_symbols"],True) for q in r)
    tab=pools[r[0]["target_id"]]
    f=[i for i,x in enumerate(tab["rows"]) if x["valid"] and x["fingerprint"]]
    pair=[tab["distance"][i][j] for i,j in combinations(f,2)]
    div.append(dict(arm=arm,target=t,requests=len(r),reduced_unique=len(nn),reduced_train_seen=sum(n for c,n in nn.items() if c in A),
          reduced_train_seen_rate=sum(n for c,n in nn.items() if c in A)/len(r),
          elements=len(v),element_coverage=len(v)/len(elements),N_mean=float(np.mean([len(q["atom_symbols"]) for q in r])),
          N_counts=json.dumps(dict(Counter(len(q["atom_symbols"]) for q in r))),geometry_pairs=len(pair),
          pairwise_structure_distance=float(np.mean(pair)) if pair else None))
    agg[arm]+=r
write_csv(REPORT/"P208_Composition_Training_Overlap.csv",div)
for a,r in sorted(agg.items()):
    z={s for q in r for s in q["atom_symbols"]}
    pf=[frozenset(x["atom_symbols"]) for x in r]
    em=Counter(s for q in r for s in q["atom_symbols"])
    prob=np.array(list(em.values()))/sum(em.values())
    perf.append(dict(arm=a,n=len(r),unique_elements=len(z),element_coverage=len(z)/len(elements),element_entropy=float(-(prob*np.log2(prob)).sum()),
                     unique_element_sets=len(set(pf)),N_distribution=json.dumps(dict(Counter(len(q["atom_symbols"]) for q in r))),
                     reasonable_CIF=kinds[a]["UNIQUE_CIF"],failure_counts=dict(kinds[a])))
write_csv(REPORT/"P208_Diversity_And_Failure_Aggregates.csv",perf)
dump(D/"verification210.json",dict(status="PASS",logical_p208=len(raw),shared_topology_requests=len(actual),
     no_old_target_overlap=True,checked_legacy_files=len(s),seed_names=[20601,20602],P146_Final_accessed=False))
print("PASS verified 1024 paired arm rows and",len(actual),"shared real draws")
