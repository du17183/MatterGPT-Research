"""CPU shadow replay for isolated grammar snapshots and random streams."""
from copy import deepcopy
import random
from collections import defaultdict
from core166 import ROOT, cohort, stable, table
from codecs153 import C2, TOKENS, WINDOW
from mask30 import Prefix, Masks


def state_for(tokens):
    state=Prefix(C2)
    for token in tokens:
        state.append(TOKENS[token])
    return state


def signature(state):
    return (state.phase,state.n,state.coverage_bits,state.u,state.v,
            tuple(sorted(state.keys)))


raw,pools=cohort("P115_C2_MLE")
out=[]
masks=Masks(C2)
for pool in pools[:10]:
    r=[raw[row["id"]] for row in pool["rows"][:2]]
    assert r[0]["condition"]==r[1]["condition"]
    shared=tuple(r[0]["prompt"])
    assert shared==tuple(r[1]["prompt"])
    root=state_for(shared)
    before=signature(root)
    streams={row["record_id"]:int(stable(("N20 branch shadow",row["record_id"]))[:16],16) for row in r}
    assert len(set(streams.values()))==2
    separate={}
    branch={}
    for index,row in enumerate(r):
        ident=row["record_id"]
        rng=random.Random(streams[ident])
        seq=row["token_ids"][:row["logical_tokens"]]
        copied=deepcopy(root)
        expected=state_for(shared)
        check=[]
        for j,token in enumerate(seq[len(shared):len(shared)+9-index],len(shared)):
            assert tuple(masks.allowed_ids(copied,WINDOW-j))==tuple(masks.allowed_ids(expected,WINDOW-j))
            copied.append(TOKENS[token])
            expected.append(TOKENS[token])
            assert signature(copied)==signature(expected)
            check.append(rng.getrandbits(64))
        branch[ident]=copied
        ref_rng=random.Random(streams[ident])
        assert check==[ref_rng.getrandbits(64) for _ in check]
        separate[ident]=(rng.getstate(),signature(copied))
    deleted,keep=(row["record_id"] for row in r)
    reclaimed=branch.pop(deleted)
    del reclaimed
    assert signature(branch[keep])==separate[keep][1] and signature(root)==before
    leftover=random.Random()
    leftover.setstate(separate[keep][0])
    once=leftover.getrandbits(64)
    leftover.setstate(separate[keep][0])
    assert leftover.getrandbits(64)==once
    out.append(dict(target=pool["target_id"],root_isolated=True,cpu_shadow_cancel=True,
                    recovered_mask_equivalent=True,rng_pair_replay=True,kept_record=keep))
table(next(ROOT.glob("P164_N19_*"))/"N20_Shadow_Branch_Lifecycle.csv",out)
