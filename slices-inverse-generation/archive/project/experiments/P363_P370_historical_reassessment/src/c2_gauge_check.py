"""Test representation preservation on in-domain gauge switchings and controls."""
import json
import random
from pathlib import Path

from c2_pilot import C2, compare, kernel

OUT = Path(__file__).resolve().parents[1]
rng = random.Random(363501)
def run():
    # Directed convention r(v)+t-r(u). Site gauge shift g sends t to t+g(u)-g(v).
    edges = [(0,0,(0,0,1)),(0,1,(0,0,0)),(0,1,(1,0,0)),
             (1,2,(0,1,0)),(2,2,(1,0,0)),(0,2,(1,0,1))]
    labels = ["Si","Na","Cl"]
    accepted = []
    dropped = 0
    for i in range(384):
        gauges = [(rng.randint(-1,1), rng.randint(-1,1),0) for _ in labels]
        transform = rng.sample(range(3),3)
        perm = rng.sample(range(3),3)
        z = [""]*3
        for j,name in enumerate(labels):
            z[perm[j]] = name
        voltage = []
        order = rng.sample(edges,len(edges))
        for u,v,t in order:
            new_vector = tuple(t[j] + gauges[u][j] - gauges[v][j] for j in range(3))
            voltage.append((perm[u],perm[v],tuple(new_vector[j] for j in transform)))
        if any(any(abs(t)>1 for t in vec) for _,_,vec in voltage) or not any(gauges[0]!=v for v in gauges[1:]):
            dropped += 1
            continue
        words = z + [piece for u,v,vec in voltage for piece in (str(u),str(v),"".join("-o+"[n+1] for n in vec))]+["<"]
        if not all(w in C2.stoi for w in words):
            dropped += 1
            continue
        accepted.append(dict(id=f"gauge_{i}",tokens=[C2.stoi[w] for w in words]))
    assert accepted
    result = compare(accepted,kernel(),True)
    (OUT/"raw/c2_gauge_check.json").write_text(json.dumps(dict(generated=384,tested=len(accepted),out_of_support=dropped,checks=result),indent=2))

if __name__=="__main__":
    run()
