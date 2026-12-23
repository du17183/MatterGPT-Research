"""Strong P339 control: ordinary component memoization using exact declared inputs."""
import gzip
import json
import pickle
from pathlib import Path
from time import perf_counter
from collections import Counter
from dependency import ROOT,P314,OUT,Executor,stages,freeze,compare,dump_csv

class ExactNodes:
    def __init__(self):
        self.cache={}
        self.events=[]
    def run(self,name,fields,output,all_state):
        start=perf_counter()
        key=freeze((name,fields))
        old=self.cache.get(key)
        found=old is not None
        lookup=perf_counter()-start
        t=perf_counter()
        if not found:
            val=output()
            self.cache[key]=freeze(val)
        else:val=pickle.loads(old)
        self.events.append(dict(node=name,reused=found,lookup_s=lookup,cache_bytes=sum(len(k)+len(v) for k,v in self.cache.items())))
        return val

def main():
    initial=json.loads((P314/"manifests/discovery.json").read_text())
    import csv
    tested=set(r["case_id"] for r in csv.DictReader((OUT/"P339_Shared_Computation_Results.csv").open()))
    data=[]
    for r in initial:
        if r["case_id"] in tested:
            q=P314/"P314_p96_source_and_runtime_audit/profile/cases"/r["case_id"]/"inputs.json.gz"
            data.append((r,json.loads(gzip.open(q,"rt").read())))
    output=[]
    for i,pair in enumerate(data):
        controls={"typed_node_memo":ExactNodes(),"versioned_dag":Executor("dag")}
        schedule=["observed","exact_repeat","cocycle","cell","parameter","exact_repeat"]
        for j,kind in enumerate(schedule):
            res={};times={};ns={}
            order=list(controls)
            if (i+j)%2:order.reverse()
            for label in order:
                e=controls[label];t=perf_counter();n=len(e.events)
                res[label]=stages(pair,e,kind,"native")
                times[label]=perf_counter()-t
                ns[label]=e.events[n:]
            a,b=order
            exact=all(compare(res[a],res[b],k)[0] for k in res[a])
            assert exact
            for label in order:
                output.append(dict(case_id=pair[0]["case_id"],phase=kind,step=j,arm=label,wall_s=times[label],node_hits=sum(x["reused"] for x in ns[label]),
                    vendor_hit=ns[label][0]["reused"],bytes_high=max(x["cache_bytes"] for x in ns[label]),exact=exact))
    dump_csv("P339_Strong_Plain_Node_Memo.csv",output)
    counts=Counter()
    for r in output:counts[r["arm"]]+=r["node_hits"]
    print(len(output),counts,flush=True)
if __name__=="__main__":main()
