"""Test multi-window cohort guards from real frozen trajectory supports."""
from functools import partial
from itertools import product
from pathlib import Path
import sys

from cohort_guard import GUARDS,protect

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent/'innovation2-cross-wave34/src'))
from first_departure import main

MIXES=(
    ('quotient','opposite_ends','independent',(8,32,56,80)),
    ('quotient','coherent','stagger',(8,40,72,104)),
    ('quotient_persistent','source_image','stagger',(8,32,56,80)),
    ('quotient_high','staged','late',(8,40,80,112)),
    ('typed_persistent','endpoints','mirror',(8,32,56,80)),
)
POLICIES={f'{guard}/{i}':(*base,partial(protect,guard=guard))
          for guard,(i,base) in product(GUARDS,enumerate(MIXES))}


if __name__=='__main__':
    main(ROOT,POLICIES)
