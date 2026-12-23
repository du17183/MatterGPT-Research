"""Check the exhausted-edge and rejected-native branches without replacements."""
from tempfile import TemporaryDirectory
from pathlib import Path
import torch

from locations import ROOT,W41,read,save
from edit_engine import finalize,make_candidate
from periodic import Graph,G,SHIFT,STOI


def main():
    case=read(ROOT/"raw/cpu-validation.json")["cases"][0]
    panel=W41/"raw"/f"live-{case['group']}-s{case['seed']}-a0-generate"
    # Cases retain their target identity rather than assuming a specific pool.
    rows=next(r["proposals"][:4] for p in sorted(panel.glob("proposal-ledger/*.json"))
              for r in [read(p)] if r["proposals"][0]["target_id"]==case["target"])
    src=rows[case["lane"]]
    graph=Graph.parse(src["slices"])
    a,b,k=graph.edges[case["position"]]
    class OnlyOldEdge:
        g=G
        def allowed_ids(self,state,_):
            return {"edge":(STOI[str(a)],),"second":(STOI[str(b)],),"image":(STOI[SHIFT[k]],)}[state.phase]
    calls=[]
    def logits(words):
        calls.append(len(words))
        return torch.zeros(len(STOI))
    fallback=make_candidate(graph,case["position"],logits,OnlyOldEdge())
    assert fallback["reason"]=="NO_ALTERNATIVE" and fallback["forward_calls"]==len(calls)==2
    class Reject:
        calls=0
        def check(self,texts):
            self.calls+=1
            return [False]*len(texts)
    records=[dict(source=0,destination=4,reason="READY_NATIVE",proposed_slices=case["proposed_slices"],accepted=False),
             dict(source=1,destination=5,reason="NO_ALTERNATIVE",accepted=False)]
    with TemporaryDirectory() as output:
        root=Path(output)
        v=Reject()
        queue=finalize(rows,dict(teacher_attempts=records),v,root,0,"a4")
        ledger=read(root/"proposal-ledger/000.json")
        assert len(queue)==3 and len(ledger["proposals"])==6 and v.calls==1
        assert all(ledger["proposals"][i]["slices"]==rows[i-4]["slices"] for i in (4,5))
        assert not any(x.get("edited",False) for x in queue)
    save(ROOT/"raw/fallback-validation.json",dict(gate="PASS",attempted_prefix_calls=calls,
                                                       finalization_native_batches=v.calls,unchanged_source_slots=2))


if __name__=="__main__":
    main()
