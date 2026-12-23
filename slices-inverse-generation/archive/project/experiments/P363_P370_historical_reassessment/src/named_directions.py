"""Expand historical multi-direction tables to one row per audited named method."""
import csv
from pathlib import Path
from history import reason, write

R=Path(__file__).resolve().parents[1]
EX=R.parent
CAMPAIGNS=("P290","P313","P337","P357","P362")

def get(z, *options):
    return next((z[k] for k in options if z.get(k)), "")

def main():
    out=[]
    for stage in CAMPAIGNS:
        path=next(EX.glob(f"*/{stage}_*/{stage}_20_Directions_Comparison.csv"))
        with path.open(newline="") as f:
            for idx,z in enumerate(csv.DictReader(f),2):
                verdict=get(z,"verdict","decision","disposition")
                limitation=get(z,"why","reason","finding","limitation","limit","main_risk","risk")
                effect=get(z,"effect","finding","median_local_time_reduction","local_reduction_median_DIAGNOSTIC","local_reduction")
                clause,direction=reason(verdict+" "+limitation)
                out.append(dict(campaign=stage,id=z["id"],name=get(z,"title","method","name","direction"),
                                original_status=verdict,reason_evidence=limitation,measured=effect,
                                category=clause,reassessment=direction,baseline=get(z,"strong_baseline","fair_baseline","reference","baseline"),
                                external_method=get(z,"refs","prior"),source=f"{path.relative_to(EX)}:{idx}"))
    write("P363_Named_Direction_Reassessment.csv",out)
if __name__=="__main__":
    main()
