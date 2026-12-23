"""Run the same split native-validation entry point with the fused legal-mask kernel."""
import ast
from pathlib import Path
import sys

ORIGINAL=Path(__file__).resolve().parents[2]/"innovation2-wave8/src/split_device.py"
sys.path.insert(0,str(ORIGINAL.parent))
program=ast.parse(ORIGINAL.read_bytes(),filename=str(ORIGINAL))
main,=[node for node in program.body if isinstance(node,ast.FunctionDef) and node.name=="main"]
block,=[node for node in main.body if isinstance(node,ast.Try)]
i,=[i for i,node in enumerate(block.body) if isinstance(node,ast.ImportFrom) and node.module=="device_graph"]
block.body[i+1:i+1]=ast.parse("from fused_mask import fuse\nDeviceLoop = fuse(DeviceLoop)").body
exec(compile(ast.fix_missing_locations(program),str(ORIGINAL),"exec"),
     {"__file__":str(ORIGINAL),"__name__":"__main__"})
