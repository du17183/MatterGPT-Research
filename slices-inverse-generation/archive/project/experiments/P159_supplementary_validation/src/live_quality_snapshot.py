"""Describe durable current endpoints without making stepwise decisions."""
import csv
from pathlib import Path
from statistics import mean

root=Path(__file__).resolve().parents[1]
for folder in sorted((root/"data").glob("screen*")):
    fil=folder/"per_target_metrics.csv"
    if not fil.exists():
        continue
    with fil.open() as f:
        data=list(csv.DictReader(f))
    raw=[r for r in data if r["selection"]=="RAW"]
    d4=[r for r in data if r["selection"]=="D4"]
    targets={r["target"] for r in raw}
    if len(targets) not in (64,128) or len(d4)!=len(targets):
        continue
    print(folder.name, len(targets), *(f"{mean(float(x[k]) for x in b):.5f}" for b,k in
        ((raw,"valid"),(d4,"valid"),(d4,"eform_hit"),(d4,"gap_hit"),(d4,"joint"),(d4,"unique_ratio"),(d4,"geometry"))))
