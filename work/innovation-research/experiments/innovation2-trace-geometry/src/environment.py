from common import *
import platform,inspect,importlib.metadata as meta
def inventory():
 info=dict(python=platform.python_version(),versions={k:meta.version(k) for k in ['numpy','scipy','pymatgen']},source={k.__name__:sha(Path(inspect.getfile(k)).read_bytes())for k in [Structure,StructureMatcher,Lattice,DLSVolumePredictor]})
 if (C/'environment.json').exists():assert info==load(C/'environment.json')
 else:save(C/'environment.json',info)
inventory()
