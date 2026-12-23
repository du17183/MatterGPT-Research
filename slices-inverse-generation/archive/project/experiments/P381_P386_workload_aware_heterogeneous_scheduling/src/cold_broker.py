"""Library-only CPU preloader. Each downstream cohort loads a fresh NequIP model."""
import array
import json
import os
from pathlib import Path
import runpy
import socket
import struct
import sys
from time import monotonic

from common_s01 import OUT,P370,dump
from staged_worker import worker


def reap():
    while True:
        try:
            if os.waitpid(-1,os.WNOHANG)[0]==0:
                break
        except ChildProcessError:
            break


def main():
    address=sys.argv[1]
    owner=int(sys.argv[2])
    ready=Path(sys.argv[3]) if len(sys.argv)>3 else OUT/"manifests/cold_broker_import.json"
    started=monotonic()
    from slices import relax_backends
    relax_backends._compiled_name("S","cpu","torchscript",False)
    from nequip.integrations.ase import NequIPCalculator
    import replay95
    runpy.run_path(str(P370/"src/p96_worker.py"))
    replay95.initialize()
    import torch
    assert not torch.cuda.is_initialized()
    listener=socket.socket(socket.AF_UNIX,socket.SOCK_SEQPACKET)
    listener.bind("\0"+address)
    listener.listen(4)
    listener.settimeout(.25)
    dump(ready,dict(library_import_s=monotonic()-started,torch=torch.__version__,
        protocol="shared imports, fresh calculator plus workers per arm",gpu_initialized=False))
    print("Library preload ready",flush=True)
    while True:
        reap()
        try:c,_=listener.accept()
        except TimeoutError:continue
        with c:
            pid,uid,gid=struct.unpack("3i",c.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))
            if pid!=owner or uid!=os.getuid():
                continue
            width=array.array("i").itemsize
            data,msg,flags,_=c.recvmsg(65536,socket.CMSG_SPACE(24*width))
            handle=json.loads(data)
            if handle.get("stop"):
                reap()
                return
            descriptors=array.array("i")
            for level,kind,raw in msg:
                if level==socket.SOL_SOCKET and kind==socket.SCM_RIGHTS:
                    descriptors.frombytes(raw[:len(raw)//width*width])
            if len(descriptors)!=2*len(handle["workers"]):
                raise ValueError("Cohort did not supply two channels per worker")
            pid=os.fork()
            if pid:
                for d in descriptors:os.close(d)
                c.send(str(pid).encode())
                continue
            c.close()
            listener.close()
            os.setsid()
            root=Path(handle["root"])
            with (root/"template.log").open("w") as log:
                os.dup2(log.fileno(),1);os.dup2(log.fileno(),2)
            slots=[x|dict(read_fd=descriptors[2*i],write_fd=descriptors[2*i+1]) for i,x in enumerate(handle["workers"])]
            try:
                worker(root,slots)
            except BaseException:
                import traceback
                traceback.print_exc()
                os._exit(1)
            os._exit(0)


if __name__=="__main__":
    main()
