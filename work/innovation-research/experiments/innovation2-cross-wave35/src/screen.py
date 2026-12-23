"""Check whether earlier periodic-graph windows reach previously missed low-yield pools."""
from itertools import product
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent/'innovation2-cross-wave34/src'))
from first_departure import main

WINDOWS={
    'a': (8,32,56,80),
    'b': (8,40,72,104),
    'c': (8,48,88),
    'd': (16,40,64,88),
    'e': (16,48,80,112),
    'f': (16,56,96),
    'g': (24,48,72,96),
    'h': (24,56,88,120),
    'i': (24,64,104),
    'j': (8,40,80,112),
}
MIXES=(
    ('quotient','coherent','stagger'),
    ('quotient','opposite_ends','independent'),
    ('quotient_persistent','source_image','sparse'),
    ('quotient_high','staged','late'),
    ('typed_persistent','endpoints','mirror'),
)
POLICIES={f'{window}/{rule}/{pattern}/{coord}':(rule,pattern,coord,points)
          for (window,points),(rule,pattern,coord) in product(WINDOWS.items(),MIXES)}


if __name__=='__main__':
    main(ROOT,POLICIES)
