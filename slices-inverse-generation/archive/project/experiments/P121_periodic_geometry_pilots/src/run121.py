"""Sequential CPU pilot launch. Failed branches remain explicit."""
import argparse
import traceback

from common121 import H,save
from a121 import A
from routes121 import B,D,J
from numerics121 import C,H_opt
from structure121 import E,F,G,I

def main():
    options=argparse.ArgumentParser()
    options.add_argument("--arm", choices=list("ABCDEFGHIJ"), action="append")
    args=options.parse_args()
    trials=zip("ABCDEFGHIJ",(A,B,C,D,E,F,G,H_opt,I,J),strict=True)
    for key,run in trials:
        if args.arm and key not in args.arm:continue
        name=H/"data"/f"{key}_decision.json"
        if name.exists():
            raise SystemExit(f"preserve the existing decision before retrying {name}")
        try:
            out=run()
        except Exception as exc:
            log=H/"logs"/f"{key}_failure.txt"
            log.write_text(traceback.format_exc())
            out=dict(status="ENGINEERING_FAILURE",error=repr(exc),trace=log.name,GPU_h=0)
            print(log.read_text(),flush=True)
        save(name,out)

if __name__=="__main__":
    main()
