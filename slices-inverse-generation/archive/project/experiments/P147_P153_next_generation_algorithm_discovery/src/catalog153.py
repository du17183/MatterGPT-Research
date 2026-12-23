"""Register actual frozen project, baseline and close prior research paths."""
from pathlib import Path
import re
from core153 import *
from p141core import p116_identity

def locate(tag):
    return sorted(EXP.glob(tag+"_*"))

def main():
    allroot=EXP.parent.parent
    labels=[]
    roots=(EXP,allroot/"experiments",EXP.parent)
    for d in roots:
        if not d.exists():continue
        for x in sorted(d.iterdir()):
            if not x.is_dir() or x==ROOT:continue
            match=re.search(r"(?:^P([0-9]+)(?=[A-Z_]|$)|(?<=_)p([0-9]+)$)",x.name)
            if not match:
                if not re.search("pilot|baseline|diagno|mattergpt",x.name,re.I):continue
                n=None
            else:n=int(next(i for i in match.groups() if i))
            if n is not None and n>146:continue
            md=sorted(y for y in x.glob("*[Dd]ecision*.md"))+sorted(y for y in (x/"reports").glob("*[Dd]ecision*.md"))
            labels.append(dict(path=str(x),phase=n,root=str(d),decision_file=str(md[0]) if md else None,
                readme=str(x/"README.md") if (x/"README.md").exists() else None,archive=str(x/"SHA256SUMS") if (x/"SHA256SUMS").exists() else None,
                note="historical directory located (index; no recursive freeze re-hash)"))
    table(MAN/"P0_P146_directory_index.csv",labels)
    lock=p116_identity()
    b=next(x for x in lock["models"] if x["training_seed"]==9301)
    cc=read(P146/"manifests/selection_before_discovery.json")
    c=next(x for x in cc["all_rows"] if x["model"]==cc["selected"])
    used={
      "B00":{"desc":"frozen MLE+C2+D2, P116 seed9301","w":b["path"],"sha":b["sha256"]},
      "B01":{"desc":"frozen MLE+C2+D4, P116 seed9301","w":b["path"],"sha":b["sha256"]},
      "B02":{"desc":"P146 selected MLE C128 with C2+D4, discovery-only comparison",
             "w":str(P146/"data/training/C_MLE/step_00128.pt"),"sha":c["sha256"]},
      "B03":{"desc":"historical fixed K2+C2+D4 (separate variant)","reference":str(locate("P114")[0])},
      "B04":{"desc":"historical PRA-MLE+C2+D4","reference":str(locate("P113")[0])},
      "B05":{"desc":"frozen B2 continuous batching","reference":str(locate("P109")[0]/"b2/engineering_summary.csv")}}
    for w in used.values():
        if "w" in w:assert sha(w["w"])==w["sha"]
    h=read(P146/"manifests/final_holdout_status.json")
    assert h["count"]==160 and h["status"]=="SEALED_NOT_EVALUATED"
    import mask30,select111,reconstruct111,property111
    sources={str(Path(m.__file__).resolve()):sha(m.__file__) for m in (mask30,select111,reconstruct111,property111)}
    assert sources[str(Path(mask30.__file__).resolve())]==lock["config"]["service"]["c2_source_sha256"]
    save(MAN/"frozen_baselines.json",used)
    save(MAN/"frozen_dependencies.json",dict(frozen_sources=sources,final=160,prior_lock_sha=sha(P146/"manifests/final_holdout_status.json"),
          accessed_final_target_payload=False,historical_index_rows=len(labels)))
if __name__=="__main__":main()
