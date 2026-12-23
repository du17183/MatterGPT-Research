"""Locked test-set evaluation and offline, no-B3 validation on real generator outputs."""
from collections import Counter
from hashlib import sha256
import sys
from time import perf_counter

import torch

from model import pack
from periodic import (EXPS,REF,ROOT,Graph,Prefix,G,MASKS,STOI,ITOS,SHIFT,SYSTEMS,c2,features,native,
                      orient,position,proposal_score,read,save)
from statistics_baseline import Frequency,random_edge
from train import model_from_protocol

sys.path.insert(0,str(EXPS/"innovation2-wave3/src"))
from action_residual import model_env


def seed(value):
    return int(sha256(value.encode()).hexdigest()[:15],16)


def fit_frequency():
    frequency=Frequency()
    for r in read(ROOT/"data/train.json"):
        g=Graph.parse(r["slices"])
        for x in r["examples"]:
            if x["task"]==1:
                frequency.update(g.nodes,tuple(x["target"]))
    return frequency


def frozen_teacher():
    model,*tail=model_env(ROOT.parents[1],REF,9301)
    # The historical wrapper adds an activation capture hook which is unused here.
    model.head._forward_pre_hooks.clear()
    return model,tail[-1]


def chunks(items,size):
    return (items[i:i+size] for i in range(0,len(items),size))


def corrupted_candidates(record):
    visible=[record["graph"].normalized_edge(i) for i in range(len(record["graph"].edges)) if i!=record["position"]]
    return set(visible)|{record["graph"].normalized_edge(record["position"])}


def editor_inference(editor,records,novel):
    result={}
    measured=0.
    for group in chunks(sorted(records,key=lambda e:len(e["graph"].edges)),64):
        examples=[(features(r["graph"],r["position"],r["energy"],r["phase"],r["task"],r.get("observed")), (0,0,0)) for r in group]
        *inputs,_=pack(examples)
        args=[x.cuda() for x in inputs]
        forbidden=[corrupted_candidates(r) for r in group] if novel else None
        torch.cuda.synchronize()
        start=perf_counter()
        with torch.inference_mode():
            logits=editor(*args)
            preds,values=editor.ranked(*logits,forbidden=forbidden)
        rows=preds[:,0,:].tolist()
        measured+=perf_counter()-start
        for r,edge in zip(group,rows,strict=True):
            result[r["id"]]=tuple(edge)
    return result,measured


def autoregressive(frozen,records,novel):
    result={}
    seconds=0.
    samples=[]
    for row in records:
        pos=row["position"]
        prompt=row["graph"].slices().split()[:len(row["graph"].header)+len(row["graph"].nodes)+pos*3]
        samples.append((row,prompt))
    for group in chunks(sorted(samples,key=lambda x:len(x[1])),32):
        n=len(group)
        span=max(len(pref) for _,pref in group)+3
        tokens=torch.full((n,span),STOI[">"],device="cuda",dtype=torch.long)
        phase=torch.nn.functional.one_hot(torch.tensor([SYSTEMS.index(r["phase"]) for r,_ in group],device="cuda"),7).float()
        energy=torch.tensor([[r["energy"]] for r,_ in group],dtype=torch.float32,device="cuda")
        placed=[len(pref) for _,pref in group]
        states=[]
        for i,(row,pref) in enumerate(group):
            tokens[i,1:placed[i]+1]=torch.tensor([STOI[t] for t in pref],device="cuda")
            state=Prefix(G)
            for word in pref:
                state.append(word)
            states.append(state)
        emitted=[]
        torch.cuda.synchronize()
        started=perf_counter()
        with torch.inference_mode():
            for step in range(3):
                logits=frozen(tokens[:,:max(placed)+step+1],prop=energy,sym=phase)[0]
                choices=[]
                for i,((row,_),state) in enumerate(zip(group,states,strict=True)):
                    values=set(MASKS.allowed_ids(state,415-placed[i]-step))-{STOI["<"]}
                    if novel and step==2:
                        a,b=map(int,(emitted[0][i],emitted[1][i]))
                        blocked=corrupted_candidates(row)
                        allowed={t for t in values if orient(a,b,ITOS[t]) not in blocked}
                        values=allowed or values
                    legal=sorted(values)
                    best=legal[int(logits[i,placed[i]+step,legal].argmax())]
                    choices.append(ITOS[best])
                    state.append(ITOS[best])
                    if step<2:
                        tokens[i,placed[i]+step+1]=best
                emitted.append(choices)
        torch.cuda.synchronize()
        seconds+=perf_counter()-started
        for i,(row,_) in enumerate(group):
            a,b,w=[emitted[j][i] for j in range(3)]
            result[row["id"]]=orient(int(a),int(b),w)
    return result,seconds


def rows_to_test():
    for r in read(ROOT/"data/test.json"):
        graph=Graph.parse(r["slices"])
        for j,x in enumerate(r["examples"]):
            yield dict(x,graph=graph,energy=r["energy"],phase=r["phase"],id=f"{r['group']}:{j}")


def rows_to_real():
    for r in read(ROOT/"data/archived-real.json"):
        graph=Graph.parse(r["slices"])
        yield dict(r,graph=graph,position=position(graph,seed(r["id"])),task=1)


def summarize(records,resolved,armed):
    counts=Counter()
    by_pool={}
    output=[]
    original={r["id"]:r["graph"].quotient() for r in records}
    for r in records:
        g=r["graph"]
        edge=resolved[r["id"]]
        new=g.edit(r["position"],edge)
        text=new.slices()
        legal=c2(text,forced_initial=armed)
        parsed=legal and native(text)
        changed=False
        group=r["id"].rsplit("-",1)[0]
        if parsed:
            graph_key=new.quotient()
            changed=graph_key!=original[r["id"]]
            by_pool.setdefault(group,[]).append(graph_key)
        task=r["task"]
        counts[f"n_{task}"]+=1
        counts[f"c2_{task}"]+=legal
        counts[f"native_{task}"]+=parsed
        counts[f"changed_{task}"]+=changed
        values={}
        if "target" in r:
            values=proposal_score(edge,tuple(r["target"]))
            for label,passed in values.items():
                counts[f"{label}_{task}"]+=passed
        output.append(dict(id=r["id"],position=r["position"],task=task,prediction=edge,c2=legal,native=parsed,
                           changed=changed,**values))
    if armed:
        counts["normalized_duplicate_count"]=sum(len(v)-len(set(v)) for v in by_pool.values())
        counts["pools_with_native_output"]=len(by_pool)
    return dict(counts),output


def main():
    assert torch.cuda.is_available()
    torch.backends.mha.set_fastpath_enabled(False)
    torch.set_num_threads(3)
    net=model_from_protocol().cuda().eval()
    artifact=torch.load(ROOT/"data/editor-best.pt",map_location="cpu",weights_only=True)
    net.load_state_dict(artifact["state"])
    frequency=fit_frequency()
    teacher,hashes=frozen_teacher()
    results={}
    for panel,records in (("synthetic",list(rows_to_test())),("real",list(rows_to_real()))):
        novel=panel=="real"
        pools={}
        for method in ("random","frequency","mattergpt","editor"):
            if method=="mattergpt":
                out,spent=autoregressive(teacher,records,novel)
            elif method=="editor":
                out,spent=editor_inference(net,records,novel)
            else:
                start=perf_counter()
                out={}
                for r in records:
                    blocked=corrupted_candidates(r) if novel else ()
                    g=r["graph"]
                    out[r["id"]]=(random_edge(len(g.nodes),seed(r["id"]),blocked) if method=="random"
                                 else frequency.ranked(g.nodes,blocked)[0])
                spent=perf_counter()-start
            summary,rows=summarize(records,out,novel)
            save(ROOT/"raw"/f"evaluation-{panel}-{method}.json",rows)
            pools[method]=dict(summary,proposal_inference_seconds=spent)
            print(panel,method,pools[method],flush=True)
        results[panel]=pools
    s=results["synthetic"]
    stats_pass=all(s["editor"][f"edge_{task}"]>max(s[name][f"edge_{task}"] for name in ("random","frequency")) for task in (1,3))
    real_pass=results["real"]["editor"]["changed_1"]>0
    save(ROOT/"raw/w41e-evaluation.json",dict(results=results,selected_epoch=artifact["epoch"],frozen_teacher_hashes=hashes,
         stats_gate=stats_pass,real_legality_gate=real_pass,gate="PASS" if stats_pass and real_pass else "STOP"))


if __name__=="__main__":
    main()
