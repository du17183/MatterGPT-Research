"""Measure real CPU teacher paths and exact-key cache. No training or CUDA."""
import csv
import json
import sqlite3
import resource
from pathlib import Path
from time import perf_counter, process_time

import numpy as np
import torch
from probability_audit import (
    OUT, STAGE, PHASES, IDS, EOS, STOI, VOC, Grammar, Masks, Prefix, content_id,
    teacher, gather, probs, branch_states, sort_ids, policy_counts, write_csv, write_json, sha
)

DEST = OUT / "P377_teacher_computation_cost"


def key_for(row, contract):
    return content_id(dict(model=contract["teacher_sha256"], c2=contract["source_hashes"], temperature=contract["temperature"],
        vocabulary=contract["tokenizer_id_sha256"], precision=(contract["forward_dtype"],contract["softmax_dtype"]),
        eos=contract["end_policy"], policy="Adaptive32PlusExact", prefix=row["prefix"], condition=(row["energy"].hex(),row["system"]),
        remaining=row["remaining"]))


def storage(q,support):
    ids = np.flatnonzero(q).astype("<u2")
    vals = q[ids].astype("<f8",copy=False)
    return (len(ids).to_bytes(4,"little")+ids.tobytes()+vals.tobytes()
            +np.packbits(np.isin(np.arange(VOC),support),bitorder="little").tobytes())


def read_label(value):
    count=int.from_bytes(value[:4],"little")
    ids=np.frombuffer(value,"<u2",count=count,offset=4)
    p=np.zeros(VOC,dtype=np.float64)
    p[ids]=np.frombuffer(value,"<f8",count=count,offset=4+2*count)
    mask=np.unpackbits(np.frombuffer(value[4+10*count:],dtype=np.uint8),bitorder="little")[:VOC]
    if not np.isfinite(p).all() or abs(p.sum()-1)>1e-10 or not np.all(mask[ids]):
        raise ValueError("Cached label is corrupt")
    return p,np.flatnonzero(mask)


def make_policy(model,row,base,branches,first,policy_count,batch_size,extra):
    start=perf_counter()
    order=[int(v) for v in sort_ids(first) if first[v]>0]
    chosen=order[:policy_count]
    prepared=[(row["prefix"]+[t],row["energy"],row["system"]) for t in chosen if t!=EOS]
    prep=perf_counter()-start
    raw,timing=gather(model,prepared,batch_size)
    start=perf_counter()
    it=iter(raw)
    value=np.zeros(VOC)
    for token in chosen:
        mask=branches[token][1]
        if token == EOS:
            value[EOS]+=first[token]
        else:
            value+=first[token]*probs(next(it),mask)
    retained=float(first[chosen].sum())
    value/=retained
    combine=perf_counter()-start
    return value,dict(**base,policy=extra,retained=retained,k=len(chosen),branch_logical_rows=len(prepared),
        branch_physical_calls=len(timing),second_forward_s=sum(r["seconds"] for r in timing),
        branch_prepare_outer_s=prep,second_distribution_combine_s=combine)


def main():
    torch.set_num_threads(6)
    torch.set_num_interop_threads(1)
    lock=json.loads((OUT/"manifests/execution_lock.json").read_text())
    for name,expected in lock["source_hashes"].items():
        if sha(Path(name))!=expected:
            raise ValueError(f"Locked source changed: {name}")
    if sha(Path(lock["teacher_path"]))!=lock["teacher_sha256"]:
        raise ValueError("Teacher SHA changed")
    with (STAGE/"P376_Prefix_Manifest.csv").open(newline="") as f:
        panel=list(csv.DictReader(f))
    panels=[]
    for phase in PHASES:
        usable=[r for r in panel if r["phase"]==phase]
        usable.sort(key=lambda r: int(r["choices_first"]))
        for ix in sorted({0,len(usable)//2,len(usable)-1}):
            panels.append(usable[ix])
    m=teacher()
    g=Grammar(STOI)
    masks=Masks(g)
    profile,cache_rows,labels,replicas=[],[],[],[]
    path=DEST/"teacher_labels.sqlite"
    db=sqlite3.connect(path)
    db.execute("CREATE TABLE teacher (key TEXT PRIMARY KEY, value BLOB NOT NULL)")
    cpu_start=process_time()
    wall_start=perf_counter()
    with torch.inference_mode():
        for row in panels:
            row=dict(row,prefix=json.loads(row["prefix"]),energy=float(row["energy"]),remaining=int(row["remaining"]))
            support=json.loads(row["allowed"])
            s=Prefix(g)
            t0=perf_counter()
            for tok in row["prefix"][1:]:
                s.append(IDS[tok])
            prefix_w=perf_counter()-t0
            base=dict(id=row["id"],phase=row["phase"],support_n=len(support),prefix_tokens=len(row["prefix"]),prefix_restore_s=prefix_w)
            t0=perf_counter()
            _=str(row["gold_second"])
            profile.append(dict(**base,policy="T0 hard label",branch_physical_calls=0,branch_logical_rows=0,
                                first_physical_calls=0,first_forward_s=0,second_forward_s=0,total_wall_s=perf_counter()-t0))
            allstart=perf_counter()
            z,times=gather(m,[(row["prefix"],row["energy"],row["system"])],1)
            first_finish=perf_counter()
            first=probs(z[0],support)
            n,fail=policy_counts(np.sort(first[support])[::-1])
            mask_start=perf_counter()
            branches=branch_states(s,support,row["remaining"],masks)
            union=sorted(set().union(*(set(b[1]) for b in branches.values())))
            prep=(perf_counter()-mask_start)
            shared=perf_counter()-allstart
            reference=None
            for name,k,batch in (("T1 exact sequential",len(support),1),("T5 exact batched",len(support),48),("T2 Top4",4,48),
                                  ("T3 Top8",8,48),("T4 Adaptive32",n[4],48),("T4 Adaptive32 plus exact",n[-1],48)):
                t0=perf_counter()
                cu0=process_time()
                q,result=make_policy(m,row,base,branches,first,k,batch,name)
                duration=perf_counter()-t0
                result.update(first_physical_calls=1,first_logical_rows=1,first_forward_s=times[0]["seconds"],
                    first_outer_s=first_finish-allstart,first_softmax_sort_s=mask_start-first_finish,
                    transitions=len(support),child_masks_and_union_s=prep,
                    total_wall_s=shared+duration+prefix_w,second_cpu_process_s=process_time()-cu0,
                    token_network="CPU",gpu_time_s=0,peak_gpu_bytes=0,cap_fail=fail)
                profile.append(result)
                if name == "T1 exact sequential":
                    reference=q
                if name == "T5 exact batched":
                    replicas.append(dict(**base,tv=float(np.abs(reference-q).sum()/2),pass_gate=float(np.abs(reference-q).sum()/2)<=1e-4))
                if name == "T4 Adaptive32 plus exact":
                    label_start=perf_counter()
                    blob=storage(q,union)
                    encode=perf_counter()-label_start
                    key=key_for(row,lock)
                    assert db.execute("SELECT COUNT(*) FROM teacher WHERE key=?",(key,)).fetchone()[0]==0
                    save_start=perf_counter()
                    db.execute("INSERT INTO teacher VALUES (?,?)",(key,blob))
                    db.commit()
                    save=perf_counter()-save_start
                    tt=perf_counter()
                    replay=db.execute("SELECT value FROM teacher WHERE key=?",(key,)).fetchone()
                    assert replay is not None
                    same, union2=read_label(replay[0])
                    load=perf_counter()-tt
                    assert np.array_equal(q,same) and np.array_equal(union,union2)
                    changed=dict(row,remaining=row["remaining"]-1)
                    assert key != key_for(changed,lock)
                    assert db.execute("SELECT value FROM teacher WHERE key=?",(key_for(changed,lock),)).fetchone() is None
                    cache_rows.append(dict(**base,hits=1,misses=1,protected_changed_budget_miss=True,label_key=key,
                        encode_s=encode,commit_s=save,load_and_decode_s=load,payload_bytes=len(blob),bitwise_roundtrip=True))
                    labels.append(dict(**base,payload_bytes=len(blob),dense_float64_bytes=q.nbytes,k=n[-1],legal_union=len(union)))
            print(row["phase"],row["id"],"support",len(support),"adaptive",n[4],"fallback",fail,flush=True)
    db.close()
    write_csv(DEST/"P377_Teacher_Compute_Profile.csv",profile)
    write_csv(DEST/"P377_Branch_Forward_Count.csv",profile)
    write_csv(DEST/"P377_TopK_Comparison.csv",profile)
    write_csv(DEST/"P377_Batch_Evaluation_Results.csv",replicas)
    write_csv(DEST/"P377_Teacher_Cache_Results.csv",cache_rows)
    write_csv(DEST/"P377_Label_Storage.csv",labels)
    write_json(DEST/"resource.json",dict(sampled_prefixes=len(panels),wall_s=perf_counter()-wall_start,cpu_s=process_time()-cpu_start,
        gpu_h=0, peak_process_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, database_bytes=path.stat().st_size, cuda_initialized=torch.cuda.is_initialized(),
        note="First and C2 timings reused across CPU profile arms. Outer totals sum measured stages, not GPU estimate."))
    assert not torch.cuda.is_initialized()


if __name__=="__main__":
    main()
