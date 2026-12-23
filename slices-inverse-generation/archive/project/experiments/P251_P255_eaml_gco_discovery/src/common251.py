"""Read-only P195/P225 adapters and P251 output helpers."""
from pathlib import Path
import csv
import json
import numpy as np
import torch
import campaign as base
from campaign import CP,LABELS,ar,key,sha,write_csv,dump,read_rows,composition,tensors,plan,WINDOW
from prefix_audit import held,parse,arr_edges

ROOT=Path(__file__).resolve().parents[1]
E=ROOT.parent
D=ROOT/"data"
A=ROOT/"P251_equivalence_data_audit"
B=ROOT/"P252_eaml_training"
C=ROOT/"P253_gradient_conflict_diagnosis"
G=ROOT/"P254_gco_training"
FINAL=ROOT/"P255_final_decision"
P225=E/"P225_P246_twenty_algorithm_discovery"

def load(path):
    return json.loads(path.read_text())

def rows(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))

def lock():
    assert sha(ROOT/"prereg.md")== (ROOT/"prereg.sha256").read_text().split()[0]
    base.check_locks()

def properties(labels):
    return (labels["y"]-labels["loc"])/labels["scale"]

def net_logits(net,t,p):
    return net(t,prop=p,sym=p.new_zeros((len(p),7)))[0]

def cfg_threads(n):
    torch.set_num_threads(n)
    assert not torch.cuda.is_initialized()
