"""P155 continuation under equal structure exposure, plus free-generation endpoints."""
import json
from copy import copy
from math import ceil, cos, pi
from time import monotonic
import sys

import numpy as np
import torch
from tokenizers import Tokenizer
import train141
from core158 import ROOT, P146, P153, SEC, DATA, MAN, read, sha, save, table, gzip_rows, identity
from codecs153 import C2, EOS, INDEX, NATIVE, PAD, TOKENS, WINDOW, valid_append
from mask30 import Masks, Prefix
from sample_codec153 import samples
from train_codec153 import ARCH, CodecGPT, arrays, batchitems, loss, val

SEED = 1580155
SAMPLE_MILESTONES = (0, 8, 16)


def guard_for(lease):
    train141.ROOT = ROOT
    g = train141.GpuGuard(lease, allow_own=False)
    uuid = str(torch.cuda.get_device_properties(0).uuid)
    assert uuid in (g.uuid, g.uuid.removeprefix("GPU-"))
    torch.set_num_threads(1)
    return g


def profile(replay_rows):
    masks = Masks(C2)
    summaries = []
    for r in replay_rows:
        if r["policy"] not in ("bpe", "event"):
            continue
        state = Prefix(C2)
        seq = r["token_ids"]
        failure = None
        for i, token in enumerate(seq):
            if token not in masks.allowed_ids(state, WINDOW-i):
                failure = i
                break
            state.append(TOKENS[token])
        geom = r["geometry"]
        flags = []
        if failure is not None:
            flags.append("F09")
        if r["terminal"] == "EOS_MISSING" and len(seq) == WINDOW:
            flags.append("F12_RAW_WINDOW")
        if r["terminal"] == "EOS_MISSING" and len(seq) < WINDOW:
            flags.append("F15_TERMINAL_STATUS")
        if r["terminal"] == "DEAD_PREFIX":
            flags.append("F10_NO_LEGAL_SUFFIX_AT_STOP")
        if not geom.get("valid"):
            if geom.get("cif") and geom.get("native_valid"):
                flags.append("F14")
            elif geom.get("native_valid"):
                flags.append("F13")
            else:
                flags.append("F15_"+str(geom["status"]))
        summaries.append(dict(
            record_id=r["record_id"], arm=r["policy"], tokens=len(seq), event_state=state.phase,
            first_invalid_raw_index=failure, terminal=r["terminal"], geometry=geom["status"],
            geometry_reason=str(geom.get("reason", "UNRECORDED")), reasonable=bool(geom.get("valid")), flags="|".join(flags)))
    assert len(summaries)==512
    return summaries


@torch.inference_mode()
def field_diagnostic(m, rows, sample_limit=80):
    """Gold-chain and legal sampled-chain continuation; difficulty comes from prefix."""
    m.eval()
    ar = arrays(rows[:sample_limit], "event")
    masks = Masks(C2)
    records = []
    for i, r in enumerate(rows[:sample_limit]):
        x,y,p,s,_,_ = batchitems(ar,np.asarray([i]),"event",NATIVE,"cuda")
        h,_ = m(x,m.encode_condition(p,s))
        st=Prefix(C2)
        ix=0
        for j,u in enumerate(r["units"]):
            if len(u)==3:
                z=h[0,j]
                a,b,c=u
                base=m.distribution(z,NATIVE).cpu().numpy()
                support=masks.allowed_ids(st,WINDOW-ix)
                endpoints=len(set(support)&INDEX)
                ahat=max((int(v) for v in support if v in INDEX),key=lambda v:base[v])
                states={}
                orig=st
                for label,aa in [("gold",a),("route",ahat)]:
                    si=valid_append(orig,masks,[aa],WINDOW-ix)
                    v=m.substate(z,torch.tensor(aa,device=z.device),1)
                    l2=m.distribution(v,NATIVE).cpu().numpy()
                    l2ids=tuple(masks.allowed_ids(si,WINDOW-ix-1))
                    if not l2ids:
                        states[label]=(None,None,False,False)
                        continue
                    bb=b if label=="gold" else max(l2ids,key=lambda i:l2[i])
                    sj=valid_append(si,masks,[bb],WINDOW-ix-1)
                    l3=m.distribution(m.substate(v,torch.tensor(bb,device=z.device),2),NATIVE).cpu().numpy()
                    l3ids=tuple(masks.allowed_ids(sj,WINDOW-ix-2))
                    states[label]=(max(l2ids,key=lambda i:l2[i]),max(l3ids,key=lambda i:l3[i]) if l3ids else None,b in l2ids,c in l3ids)
                records.append(dict(id=r["id"],comp=r["comp"],raw_index=ix,declared_nodes=st.n,
                                    endpoint_support=endpoints,gold_source_top1=ahat==a,
                                    gold_second_top1=states["gold"][0]==b,gold_image_top1=states["gold"][1]==c,
                                    sampled_second_matches=states["route"][0]==b,sampled_image_matches=states["route"][1]==c,
                                    sampled_gold_second_legal=states["route"][2],sampled_gold_image_legal=states["route"][3]))
            nxt=valid_append(st,masks,u,WINDOW-ix)
            assert nxt is not None
            st=nxt
            ix+=len(u)
    return records


def profile_only():
    ev=P153/"data/codec_pilot/evaluation/work/endpoint_records.json"
    history = profile(read(ev))
    table(SEC[155]/"historical_failure_rows.csv",history)
    assert not any(x["first_invalid_raw_index"] is not None for x in history)


def train(lease):
    guard=guard_for(lease)
    assert (SEC[155]/"historical_failure_rows.csv").exists()
    allrows=list(gzip_rows(P153/"data/codec_rows.jsonl.gz"))
    tr=[r for r in allrows if r["split"]=="Train"]
    va=sorted((r for r in allrows if r["split"]=="Validation"),key=lambda r:identity("N07_validation|"+r["id"]))[:512]
    lock=read(P153/"manifests/codec_training_data_identity.json")
    assert [r["id"] for r in va]==lock["val_id"]
    assert not {r["comp"] for r in tr}&{r["comp"] for r in va}
    prior={t["composition"] for t in read(P153/"manifests/codec_panel.json")}
    panel=[r for r in read(P146/"manifests/discovery64.json") if r["composition"] not in prior]
    assert len(panel)==len({r["composition"] for r in panel})==32
    save(MAN/"extend_data_identity.json",dict(train=len(tr),valid=len(va),panel=panel,
         history_manifest_sha=sha(P153/"manifests/codec_training_data_identity.json"),
         corpus_sha256=sha(P153/"data/codec_rows.jsonl.gz"),train_seed=SEED))
    hist=P153/"N07_hierarchical_periodic_tokenizer"
    spans=read(hist/"bpe_expansions.json")
    bpe=Tokenizer.from_file(str(hist/"bpe_tokenizer.json"))
    dest=DATA/"extended_codec"
    dest.mkdir()
    for arm in ("bpe","event"):
        ck=read(P153/"data/codec_training"/arm/"receipt.json")["best"]
        assert ck["epoch"]==8 and sha(ck["checkpoint"])==ck["checkpoint_sha256"]
        z=torch.load(ck["checkpoint"],map_location="cpu",weights_only=True)
        assert z["arm"]==arm and z["arch"]==ARCH
        m=CodecGPT()
        m.load_state_dict(z["model"],strict=True)
        del z
        m=m.cuda()
        width=len(spans) if arm=="bpe" else NATIVE
        opt=torch.optim.AdamW(m.parameters(),lr=.0006,betas=(.9,.95),weight_decay=.01)
        train_data=arrays(tr,arm)
        val_data=arrays(va,arm)
        gen=np.random.default_rng(SEED)
        rows=[]
        step=structures=raw=compressed=padded=flops=0
        train_seconds=0.
        with (dest/f"{arm}_updates.jsonl").open("x",buffering=1) as log:
            for ep in range(17):
                guard.check()
                if ep:
                    m.train()
                    order=gen.permutation(len(tr))
                    t0=monotonic()
                    for k in range(0,len(order),768):
                        bucket=order[k:k+768]
                        bucket=bucket[np.argsort(train_data[-1][bucket],kind="stable")]
                        for j in range(0,len(bucket),64):
                            ii=bucket[j:j+64]
                            item=batchitems(train_data,ii,arm,width,"cuda")
                            step+=1
                            lr=.0006*min(1.,step/80)*(.15+.85*.5*(1+cos(pi*(ep-1)/16)))
                            opt.param_groups[0]["lr"]=lr
                            opt.zero_grad(set_to_none=True)
                            with torch.autocast("cuda",torch.bfloat16):
                                objective,z=loss(m,item,width,arm)
                            objective.backward()
                            grad=float(torch.nn.utils.clip_grad_norm_(m.parameters(),1.,error_if_nonfinite=True))
                            opt.step()
                            torch.cuda.synchronize()
                            bs,l,fields=item[0].shape
                            _, nr, ns, count, events, _=z
                            raw+=nr
                            compressed+=ns
                            structures+=count
                            padded+=bs*l
                            # Forward MACs proxy. Attention counts padded causal square, including masked positions.
                            d=ARCH["width"]
                            flops+=6*(ARCH["layers"]*(bs*l*(4*d*d+2*d*ARCH["ff"]) + 2*bs*l*l*d) +
                                      (bs*l+2*events)*d*width)
                            log.write(json.dumps(dict(epoch=ep,step=step,lr=lr,loss=float(objective.detach()),grad=grad,
                                        pad=bs*l,raw=nr,structures=count,events=events,analytical_flops_cumulative=flops))+"\n")
                            if step%24==0:guard.check()
                    train_seconds+=monotonic()-t0
                stat=val(m,val_data,width,arm)
                item=dict(arm=arm,additional_epochs=ep,steps=step,exposure=structures,raw_tokens=raw,
                          backbone_units=compressed,padded_positions=padded,estimated_train_flops=flops,
                          train_wall_s=train_seconds,**stat)
                if ep in (0,4,8,12,16):
                    cp=ck["checkpoint"] if ep==0 else dest/f"{arm}_plus_{ep:02d}.pt"
                    if ep:
                        torch.save(dict(arm=arm,additional_epochs=ep,arch=ARCH,model=m.state_dict(),
                                        optimizer=opt.state_dict(),train_seed=SEED),cp)
                    item.update(checkpoint=str(cp),checkpoint_sha256=sha(cp))
                if (arm=="event") and ep in (0,8,16):
                    diag=field_diagnostic(m,va)
                    table(dest/f"field_diagnostics_plus_{ep:02d}.csv",diag)
                rows.append(item)
                print(item,flush=True)
                if ep in SAMPLE_MILESTONES:
                    stage=f"{arm}_p{ep:02d}"
                    out,times=samples(m.eval(),arm,item["checkpoint_sha256"],panel,guard,spans,bpe)
                    for r in out:
                        r.update(policy=stage,record_id=stage+":"+r["request_id"])
                    save(dest/(stage+"_outputs.json"),out)
                    save(dest/(stage+"_receipt.json"),dict(requests=len(out),weight=item["checkpoint_sha256"]))
                    table(dest/(stage+"_timing.csv"),times)
        table(dest/(arm+"_learning.csv"),rows)
        del m,opt
        torch.cuda.empty_cache()
    save(MAN/"extend_done.json",dict(status="PASS",stages=SAMPLE_MILESTONES,n=len(panel)*len(SAMPLE_MILESTONES)*16))


if __name__=="__main__":
    if sys.argv[1:] == ["profile"]:
        profile_only()
    else:
        train(sys.argv[1])
