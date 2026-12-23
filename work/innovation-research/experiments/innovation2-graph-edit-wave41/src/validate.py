"""Hard preflight before any GPU model optimization."""
from collections import Counter
from hashlib import sha256

import torch

from model import encode,pack
from periodic import ROOT, Graph, SHIFT, c2, deploy_edge, features, key, read, reverse, save
from train import model_from_protocol


def main():
    assert not torch.cuda.is_initialized()
    torch.set_num_threads(3)
    torch.manual_seed(4100403)
    audit=read(ROOT/"raw/dataset.json")
    assert audit["flow"]["remaining"]>=5120 and len(audit["splits"])==3
    split=read(ROOT/"data/splits.json")
    chemistry=[{tuple(map(tuple,r["composition"])) for r in vals} for vals in split.values()]
    assert len(set.union(*chemistry))==sum(map(len,chemistry))
    seal=read(ROOT/"config/live-seal.json")
    targets=set()
    for name,entry in seal["rosters"].items():
        path=ROOT/"config"/f"roster-{name}.json"
        assert sha256(path.read_bytes()).hexdigest()==entry["sha256"]
        for r in read(path):
            targets.add(key(r["raw"]))
    assert len(targets)==24 and not targets & set.union(*chemistry)
    counts=Counter()
    sample=[]
    for name,items in split.items():
        rows=read(ROOT/"data"/f"{name}.json")
        assert len(items)==len(rows)
        for row in rows[:32]:
            g=Graph.parse(row["slices"])
            assert g.slices()==row["slices"] and c2(g.slices())
            reverted=Graph(g.header,g.nodes,tuple((b,a,SHIFT.index(reverse(SHIFT[t]))) for a,b,t in g.edges))
            assert g.quotient()==reverted.quotient()
            for x in row["examples"]:
                pos=x["position"]
                tgt=tuple(x["target"])
                assert tgt==g.normalized_edge(pos)
                observed=x.get("observed")
                edited=g.edit(pos,(0,0,0))
                inp=features(g,pos,row["energy"],row["phase"],x["task"],observed)
                hidden=features(edited,pos,row["energy"],row["phase"],x["task"],observed)
                assert inp==hidden
                assert inp==features(reverted,pos,row["energy"],row["phase"],x["task"],observed)
                flipped=Graph(g.header,g.nodes,tuple(reversed(g.edges)))
                assert inp==features(flipped,len(g.edges)-1-pos,row["energy"],row["phase"],x["task"],observed)
                if observed is not None:
                    observed_graph=g.edit(pos,observed)
                    assert observed_graph.shape()[1:]==(1,3) and c2(observed_graph.slices())
                    assert g.quotient()!=observed_graph.quotient()
                    assert tgt not in [g.normalized_edge(i) for i in range(len(g.edges)) if i!=pos]
                counts[f"feature_checks_t{x['task']}"]+=1
                if len(sample)<8:
                    sample.append(encode(row,g,x))
            counts["graph_roundtrips"]+=1
    model=model_from_protocol()
    *args,labels=pack(sample)
    pair,translation=model(*args)
    assert pair.shape==(8,210) and translation.shape==(8,210,27)
    loss,parts=model.loss(pair,translation,labels)
    loss.backward()
    assert torch.isfinite(loss) and all(p.grad is not None and torch.isfinite(p.grad).all() for p in model.parameters())
    assert model.translation_head.weight.grad.norm().item()>0 and model.atom.weight.grad.norm().item()>0
    prediction,_=model.ranked(pair,translation,k=5)
    assert prediction.shape==(8,5,3)
    assert torch.all(prediction[:,:,1]<args[0].ne(0).sum(1)[:,None])
    real=read(ROOT/"data/archived-real.json")
    for r in real[:96]:
        g=Graph.parse(r["slices"])
        assert c2(g.slices(),forced_initial=True)
        assert not c2(g.edit(0,(1,1,0)).slices(),forced_initial=True)
        assert not c2(g.slices().replace(" ooo"," xxx",1),forced_initial=True) if " ooo" in g.slices() else True
        assert deploy_edge(g,1,g.edges[1]) is not None
        counts["real_full_c2_and_native_roundtrips"]+=1
    save(ROOT/"raw/cpu-validation.json",dict(gate="PASS",checks=counts,parameters=sum(p.numel() for p in model.parameters()),
         initial_loss=float(loss.detach()),endpoint_translation_loss=parts.tolist(),device="cpu",downstream_heldout=len(targets),
         shape=[list(pair.shape),list(translation.shape)],phase="before any model training",
         visible_site_label_guarantees=["undirected reversal","visible edge order","multi-edge multiplicity"],
         general_cell_basis_invariance="UNKNOWN"))
    print("CPU GATE PASS",dict(counts),flush=True)


if __name__=="__main__":
    main()
