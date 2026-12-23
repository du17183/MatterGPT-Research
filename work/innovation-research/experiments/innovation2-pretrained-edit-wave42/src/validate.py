"""CPU tests of the live lane view, C2 replay, failure budget and reservation."""
from collections import Counter
import sys

import torch
from torch.nn.functional import one_hot

from locations import EXPS,ROOT,W41,read,save,REF
from edit_engine import cached_logits,decide_reserved,lane_view,make_candidate,target_position
from periodic import Graph,STOI,SYSTEMS,native,c2
sys.path[:0]=[str(EXPS/"innovation2-cross-wave19/src"),str(EXPS/"innovation2-eos-equivalence/src")]
from prompt_parallel import prefill_parallel
from probe_parallel import get_packed
from upper import load_cpu


@torch.inference_mode()
def main():
    assert not torch.cuda.is_initialized()
    torch.set_num_threads(3)
    items=read(W41/"config/live-seal.json")["rosters"]
    packed_type=get_packed()
    tested=[]
    outcomes=Counter()
    reservation_eligible=0
    for group,plan in items.items():
        roster=read(W41/"config"/f"roster-{group}.json")
        original,hidden,*_=load_cpu(plan["checkpoint"])
        hot=packed_type(original,2,"packed")
        for seed in plan["seeds"]:
            for pool in (0,2,5,7):
                path=W41/"raw"/f"live-{group}-s{seed}-a0-generate"/f"proposal-ledger/{pool:03d}.json"
                panel=read(path)["proposals"]
                target=roster[pool]
                for i in (0,1):
                    row=panel[i]
                    if row["status"]!="EOS" or not row["native_parse"]:
                        continue
                    graph=Graph.parse(row["slices"])
                    pos=target_position(graph,row,i)
                    full=[STOI[">"],*(STOI[w] for w in row["slices"].split())]
                    prompt=torch.tensor([full,full])
                    p=torch.tensor([[target["property"]]]*2)
                    phase=one_hot(torch.tensor([SYSTEMS.index(target["phase"])]*2),7).float()
                    prefill_parallel(hot,prompt,p,phase)
                    hidden.clear()
                    neighbor=[cache[:,:,1].clone() for cache in hot.cache]
                    untouched_depth=len(graph.header)+len(graph.nodes)+3*pos+1
                    before=[cache[:,:,0,:,:untouched_depth].clone() for cache in hot.cache]
                    hot_view=lane_view(hot,0)
                    error=[]
                    def dense(words):
                        inp=torch.tensor([[STOI[">"],*(STOI[w] for w in words)]])
                        logits=original(inp,prop=p[:1],sym=phase[:1])[0][0,-1]
                        hidden.clear()
                        return logits
                    def compare(words):
                        measured=cached_logits(hot_view,words,"cpu")
                        direct=dense(words)
                        error.append(float((measured-direct).abs().max()))
                        assert torch.allclose(measured,direct,atol=1e-4,rtol=1e-4)
                        return measured
                    actual=make_candidate(graph,pos,compare)
                    oracle=make_candidate(graph,pos,dense)
                    assert actual==oracle and actual["forward_calls"]<=3
                    assert all(torch.equal(c[:,:,1],old) for c,old in zip(hot.cache,neighbor,strict=True))
                    assert all(torch.equal(c[:,:,0,:,:untouched_depth],old) for c,old in zip(hot.cache,before,strict=True))
                    status=actual["reason"]
                    if status=="READY_NATIVE":
                        updated=Graph.parse(actual["proposed_slices"])
                        assert updated.nodes==graph.nodes and len(updated.edges)==len(graph.edges)
                        assert sum(a!=b for a,b in zip(updated.edges,graph.edges,strict=True))==1
                        assert updated.quotient()!=graph.quotient()
                        assert updated.normalized_edge(pos) not in {graph.normalized_edge(j) for j in range(len(graph.edges))}
                        assert c2(updated.slices(),forced_initial=True)
                        if native(updated.slices()):
                            status="VALID_EDIT"
                            sample=[dict(x) for x in panel]
                            sample[4].update(slices=updated.slices(),native_parse=True,edited=True)
                            reserved,event=decide_reserved(sample,[0,1,2])
                            if event:
                                assert reserved==[0,1,4] and event==dict(inserted=4,displaced=2)
                                assert decide_reserved(sample,[0,1,4])==([0,1,4],None)
                                reservation_eligible+=1
                        else:
                            status="NATIVE_REJECT"
                    tested.append(dict(group=group,seed=seed,target=row["target_id"],lane=i,checkpoint=plan["checkpoint"],
                                       max_logits_error=max(error,default=0),outcome=status,**actual))
                    outcomes[status]+=1
    assert len(tested)>=40 and outcomes["VALID_EDIT"]>0 and reservation_eligible>0
    # No model work is charged for fallback when the selected source did not reach EOS.
    empty=[dict(native_parse=False,edited=False)]*6
    assert decide_reserved(empty,[0,1,2])==([0,1,2],None)
    save(ROOT/"raw/cpu-validation.json",dict(gate="PASS",device="cpu",cases=tested,
          summary=outcomes,verified_reservation_cases=reservation_eligible,
          post_edit_matches_dense=len(tested),untouched_prefix_and_other_lane_pass=len(tested),
          max_logits_error=max(x["max_logits_error"] for x in tested),
          forward_calls_total=sum(x["forward_calls"] for x in tested)))
    print(len(tested),dict(outcomes),reservation_eligible,flush=True)


if __name__=="__main__":
    main()
