"""Bounded probability transfer away from the middle modal action."""
from pathlib import Path
import sys

import torch

EXPS=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(EXPS/'innovation2-cross-wave23/src'))
from window import CHECKPOINTS,SIGNALS,choose,summaries

FLOORS=(.08,.14,.20,.30,.45)
WINDOW=16
LR=.005


def adjusted(base,raw,floor):
    maximum,modal=base.max(-1,keepdim=True)
    rawmax=raw.gather(-1,modal)
    acceptable=(raw>=rawmax*LR)&(raw>0)
    acceptable=acceptable.scatter(-1,modal,False)
    alt=raw.masked_fill(~acceptable,0.)
    mass=alt.sum(-1,keepdim=True)
    transfer=(maximum-(1-floor)).clamp_min(0.)*(mass>0)
    new=base+transfer*(alt/mass.clamp_min(1e-12))
    return new.scatter(-1,modal,maximum-transfer)
