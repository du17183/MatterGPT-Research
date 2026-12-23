"""First failure attribution without treating downstream symptoms as root causes."""
from collections import Counter
from core159 import ROOT,DATA,read,table,csv_rows
from codecs153 import C2,TOKENS,WINDOW,EOS
from mask30 import Masks,Prefix
import sys

res=[]
for arm in sys.argv[1:]:
    d=DATA/("quality_cpu_"+arm)
    archive=read(d/"evaluation/work/endpoint_records.json")
    masks=Masks(C2)
    for r in archive:
        s=Prefix(C2)
        observed=r["token_ids"][:r["logical_tokens"]]
        stage=None
        first=None
        for j,k in enumerate(observed):
            if k not in masks.allowed_ids(s,WINDOW-j):
                first=j
                old_phase=s.phase
                stage={"second":"ENDPOINT_SECOND","image":"IMAGE_FIELD","atoms":"ATOM_OR_FIRST_ENDPOINT","edge":"FOLLOWUP_OR_EOS"}.get(old_phase,old_phase)
                break
            s.append(TOKENS[k])
        h=r["geometry"]
        if first is None and s.phase!="ended":
            stage="RAW_LIMIT_OR_INCOMPLETE" if r["logical_tokens"]>=WINDOW else "NO_COMPLETE_EOS"
        if first is None and s.phase=="ended" and not h.get("valid"):
            stage="RECONSTRUCTION_OR_GEOMETRY"
        if stage or not h.get("valid"):
            res.append(dict(arm=arm,row=r["row_id"],target=r["target_id"],first_illegal_index=first,
                 first_observable_failure=stage or "UNCLASSIFIED",terminal=r["terminal"],geometry_status=h["status"],
                 geometry_reason=h.get("reason",""),source_possible_cause_unidentified=True))
table(ROOT/"P159D_generation_quality/P159D_Per_Request_Failures.csv",res)
