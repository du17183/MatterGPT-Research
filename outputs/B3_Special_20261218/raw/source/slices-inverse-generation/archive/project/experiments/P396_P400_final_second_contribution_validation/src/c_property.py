"""Read-only frozen property evaluators, separated by their existing CPU environments."""
from concurrent.futures import ProcessPoolExecutor
import math, os, sys
from time import perf_counter

from p400_common import OUT, put, read


def init(mode):
    if mode=="P0":
        import proxy97
        proxy97.init("P0")
    elif mode=="ALIGNN":
        import properties110
        properties110.setup()
    else:
        raise ValueError(mode)


def work(item):
    mode,digest,r=item
    start=perf_counter()
    if mode=="P0":
        import proxy97
        from pymatgen.core import Structure
        try:
            value=proxy97.predict(Structure.from_dict(read(r["structure_json"])))
            if not math.isfinite(value):raise ValueError("nonfinite prediction")
            evidence=dict(P0=value)
        except (ValueError,RuntimeError,KeyError,ArithmeticError,TypeError) as e:
            evidence=dict(P0=None,error=repr(e))
        evidence["weight_sha"]=proxy97.identity
    else:
        import properties110
        evidence=properties110.job(r)
    import torch
    assert not torch.cuda.is_initialized()
    return digest,evidence|dict(seconds=perf_counter()-start)


def main():
    mode=sys.argv[1]
    assert os.environ["CUDA_VISIBLE_DEVICES"]==""
    vals=read(OUT/"raw/property_jobs.json")
    start=perf_counter()
    out={}
    with ProcessPoolExecutor(max_workers=2,initializer=init,initargs=(mode,)) as pool:
        for digest,result in pool.map(work,((mode,k,v) for k,v in vals.items()),chunksize=1):
            out[digest]=result
    put(OUT/"raw"/f"properties_{mode}.json",out)
    print(mode,"CPU",len(vals),round(perf_counter()-start,3),flush=True)


if __name__=="__main__":
    main()
