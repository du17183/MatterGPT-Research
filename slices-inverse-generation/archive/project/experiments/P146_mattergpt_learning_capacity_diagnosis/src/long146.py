"""Use the completed long MLE weight as a prespecified descriptive comparator."""
import sys
import torch
from p146 import *
import train141
from condition141 import setup
from infer146 import decode, r_ck

def main(lease):
    train141.ROOT=ROOT
    guard=train141.GpuGuard(lease,allow_own=False)
    assert not guard.lk["idle_resident_pids"]
    torch.set_num_threads(1)
    assert str(torch.cuda.get_device_properties(0).uuid) in (guard.uuid,guard.uuid.removeprefix("GPU-"))
    ck=r_ck("C_MLE",5000)
    gg=read(MAN/"selection_before_discovery.json")
    assert any(r["sha256"]==ck["sha256"] and not r["pass_guards"] for r in gg["all_rows"])
    identity0=read(MAN/"inference_identity.json")
    assert identity0["f_panel"]==sha(MAN/"discovery64.json")
    assert not (DATA/"discovery/evaluation").exists()
    m,g,c,_=setup("cuda","DUAL_CENTER",ck)
    decode(guard,m,g,c,ck,read(MAN/"discovery64.json"),("center",),("C2",),8,"C_LONG","discovery")
    save(MAN/"long_diagnostic_inference_done.json",dict(weight=ck["sha256"],validation_failed=True,n=64))
if __name__=="__main__":main(sys.argv[1])
