from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from fit import main
if __name__=='__main__':main(sys.argv[1] if len(sys.argv)>1 else 'cpu',['I12'])
