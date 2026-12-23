"""Attach the W41 replacement slots to the historical four-lane decoder."""
import ast
from pathlib import Path
import sys
from time import perf_counter

ROOT=Path(__file__).resolve().parents[1]
EXPS=ROOT.parent
SPLIT=EXPS/"innovation2-wave8/src/split_device.py"


class Runtime:
    def __init__(self,arm,device):
        import torch
        from benchmark import fit_frequency,seed,corrupted_candidates
        from model import pack
        from periodic import Graph, c2, features, position
        from pool_selection import publish
        from train import model_from_protocol
        self.arm=arm
        self.torch=torch
        self.graph=Graph
        self.c2=c2
        self.features=features
        self.pack=pack
        self.seed=seed
        self.position=position
        self.forbidden=corrupted_candidates
        self.publish=publish
        if arm=="a2":
            self.frequency=fit_frequency()
        else:
            self.net=model_from_protocol().to(device).eval()
            artifact=torch.load(ROOT/"data/editor-best.pt",map_location="cpu",weights_only=True)
            self.net.load_state_dict(artifact["state"])

    def expand(self, rows, stats, target, validator):
        started=perf_counter()
        assert len(rows)==4
        expanded=[*rows]
        records=[]
        for i in (0,1):
            row=rows[i]
            rec=dict(source=i,destination=i+4,accepted=False,reason="SOURCE_UNAVAILABLE")
            records.append(rec)
            if not row["native_parse"] or row["status"]!="EOS":
                continue
            g=self.graph.parse(row["slices"])
            if len(g.edges)<2:
                continue
            pos=self.position(g,self.seed(str(row["sampling_seed"])+":"+str(i)))
            assert g.shape()[1:][0]>=1
            rec.update(position=pos,graph=g,forbidden=self.forbidden(dict(graph=g,position=pos)),
                       reason="NO_LEGAL_ALTERNATIVE")
        valid=[r for r in records if "graph" in r]
        if valid:
            model_start=perf_counter()
            if self.arm=="a3":
                torch=self.torch
                examples=[(self.features(r["graph"],r["position"],target["property"],target["phase"],1),(0,0,0)) for r in valid]
                with torch.inference_mode():
                    *tensors,_=self.pack(examples)
                    prediction,scores=self.net.ranked(*self.net(*(x.cuda() for x in tensors)),
                                                      forbidden=[r["forbidden"] for r in valid])
                    pred=[tuple(p[0]) if s[0]>-1e8 else None for p,s in zip(prediction.tolist(),scores.tolist(),strict=True)]
                stats["editor_forward_batches"]=1
            else:
                proposals=[self.frequency.ranked(r["graph"].nodes,r["forbidden"]) for r in valid]
                pred=[v[0] if v else None for v in proposals]
                stats["editor_forward_batches"]=0
            stats["editor_content_seconds"]=perf_counter()-model_start
            to_check=[]
            for r,p in zip(valid,pred,strict=True):
                if p is None:
                    continue
                g=r["graph"]
                edited=g.edit(r["position"],p)
                r["proposed_edge"]=p
                r["proposed_slices"]=edited.slices()
                if not self.c2(r["proposed_slices"],forced_initial=True):
                    r["reason"]="C2_REJECT"
                elif edited.quotient()==g.quotient():
                    r["reason"]="EQUIVALENT_GRAPH"
                else:
                    to_check.append(r)
            accepted=validator.check([r["proposed_slices"] for r in to_check])
            for r,pass_native in zip(to_check,accepted,strict=True):
                r.update(accepted=pass_native,reason="VALID_EDIT" if pass_native else "NATIVE_REJECT")
        for r in records:
            raw=rows[r["source"]]
            idx=r["destination"]
            expanded.append(dict(raw,draw=idx,request_id=f"{raw['target_id']}-{idx}",
                                 reconstruction_seed=int(raw["sampling_seed"])+idx,
                                 slices=r["proposed_slices"] if r["accepted"] else raw["slices"],
                                 edited=r["accepted"],edit_source=r["source"],forward=0,
                                 tape_sha=None))
            r.pop("graph",None)
            r.pop("forbidden",None)
        assert len(expanded)==6
        stats.update(editor_attempts=records,full_proposals=4,editor_total_seconds=perf_counter()-started)
        return expanded


def main(arm):
    assert arm in ("a2","a3")
    assert __import__("json").loads((ROOT/"raw/w41e-evaluation.json").read_bytes())["gate"]=="PASS"
    sys.path.insert(0,str(SPLIT.parent))
    tree=ast.parse(SPLIT.read_bytes(),filename=str(SPLIT))
    mainfn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="main")
    body=next(n for n in mainfn.body if isinstance(n,ast.Try))
    env_index=next(i for i,n in enumerate(body.body) if isinstance(n,ast.Assign) and ast.unparse(n.targets[0])=="env")
    body.body[env_index+1:env_index+1]=ast.parse("runtime = _runtime(_arm,'cuda')").body
    finish=next(n for n in body.body if isinstance(n,ast.FunctionDef) and n.name=="finalize")
    dest=next(i for i,n in enumerate(finish.body) if isinstance(n,ast.Assign) and ast.unparse(n.targets[0])=="dest")
    finish.body[dest:dest]=ast.parse(
        "rows = runtime.expand(rows,stats,roster[j],v)\nrows = runtime.publish(rows,stats,args.out,j,'s0n6g1')").body
    scope=dict(__file__=str(SPLIT),__name__="__main__",_runtime=Runtime,_arm=arm)
    exec(compile(ast.fix_missing_locations(tree),str(SPLIT),"exec"),scope)


if __name__=="__main__":
    main(sys.argv.pop(1))
