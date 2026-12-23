import os,sys
from pathlib import Path
D=Path(os.environ['D'])
sys.path.insert(0,str(Path(os.environ['W47'])/'src'))
import runtime44
os.environ['SLICES_MODEL_CACHE']=str(D/'build/nequip')
from variants47 import *
