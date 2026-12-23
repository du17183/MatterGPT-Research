"""Reversible elision of C2-forced words, restricted to admitted P45 training rows."""
from pathlib import Path
import csv
import hashlib
import time
from data45 import get, STOI
from constraints import Grammar
from mask30 import Masks,Prefix

OUT=Path(__file__).resolve().parents[1]
G=Grammar(STOI)
WINDOW=415

def apply(code, encode):
    mask= Masks(G)
    state=Prefix(G)
    out=[]
    n=0
    forced=0
    for position in range(WINDOW):
        if state.phase=="ended":break
        allowed=mask.allowed_ids(state,WINDOW-position)
        if not allowed:raise ValueError(f"empty legal support at {position}")
        if len(allowed)==1:
            forced+=1
            t=allowed[0]
            if encode:
                if n==len(code) or code[n]!=t:raise ValueError("forced mismatch")
                n+=1
        else:
            if n==len(code):raise ValueError("ambiguous end of payload")
            t=code[n]
            n+=1
        if t not in allowed:raise ValueError(f"illegal word {t}")
        if not encode or len(allowed)>1:out.append(t)
        state.append(G.itos[t])
    if state.phase!="ended" or n!=len(code):raise ValueError("nonterminal or trailing payload")
    return out,forced

def main():
    rows=sorted((q for q in get("A_train") if 24<=len(q["ids"])<=112),
                key=lambda r:hashlib.sha256(r["group"].encode()).hexdigest())[:64]
    results=[]
    for r in rows:
        seq=r["ids"][1:]
        t0=time.perf_counter()
        try:
            enc,count=apply(seq,True)
            original,n=apply(enc,False)
            assert seq==original and count==n
            try: apply(enc+[0],False)
            except ValueError:pass
            else:raise AssertionError("trailing-token mutation accepted")
            status="PASS"
        except ValueError as e:
            enc,count,status=[],None,"UNSUPPORTED:"+str(e)
        results.append(dict(group=r["group"],raw=len(seq),payload=len(enc) if count is not None else "",
                            implicit=count,status=status,paired_cpu_s=time.perf_counter()-t0))
    with (OUT/"evidence/top5_singleton_codec.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(results[0]));w.writeheader();w.writerows(results)
if __name__=="__main__":main()
