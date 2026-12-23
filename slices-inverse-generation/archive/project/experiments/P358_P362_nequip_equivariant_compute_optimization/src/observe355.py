"""Observability hooks for the frozen native topology and ASE calculator paths."""
from collections import Counter
from functools import wraps
from importlib.metadata import version
import hashlib
import inspect
import json
from pathlib import Path
import numpy as np
from time import perf_counter_ns

def signature(values):
    return {key:hashlib.sha256(np.asarray(v).tobytes()).hexdigest() for key,v in values.items() if v is not None}

def before_setup(meter):
    from slices._vendor.gfnff.calculator import GFNFFCalculator
    from slices._vendor.gfnff._lib import _lib
    from slices import gfnff_helper, relax_backends
    from nequip.integrations.ase import NequIPCalculator
    orig = GFNFFCalculator.from_nbf
    def cls_hook(cls,*a,**kw):
        return meter.observe("native_wrapper_from_nbf",orig,*a,**kw)
    GFNFFCalculator.from_nbf=classmethod(cls_hook)
    for owner,key,tag in (
        (gfnff_helper,"_selected_params","select_parameters"),
        (GFNFFCalculator,"topology_lists","topology_export_lists"),
        (relax_backends,"_load_calculator","model_deserialize"),
        (relax_backends,"_self_test","startup_selftest"),
        (_lib,"c_gfnff_calculator_init_nbf_param","native_initialize_and_params"),
        (_lib,"c_gfnff_topology_copy","native_copy_buffers"),
        (_lib,"c_gfnff_topology_sizes","native_topology_sizes"),
        (GFNFFCalculator,"deallocate","native_deallocate")):
        meter.wrap(owner,key,tag)
    return dict(calculator_file=inspect.getfile(NequIPCalculator),
                versions={k:version(k) for k in ("nequip","torch","ase","matscipy","numpy","scipy")})

def after_setup(engine,meter):
    calc=engine.geometry.original.DECODER.relaxer.relax_calc
    for i,tr in enumerate(calc.transforms):
        cls=type(tr)
        key=cls.__name__
        if not key.endswith("NeighborList"):
            continue
        orig=cls.__call__
        @wraps(orig)
        def record(obj,*a,**kw):
            z=meter.observe("neighbor_graph",orig,obj,*a,**kw)
            mat=z.get("edge_index")
            shifts=z.get("edge_cell_shift")
            if mat is not None:
                arr=np.asarray(mat)
                counts=np.bincount(arr[0],minlength=len(z["pos"]))
                shifts=np.asarray(shifts)
                meter.tape.setdefault("neighborhood",[]).append(dict(nodes=len(counts),edges=int(arr.shape[1]),
                    max_degree=int(counts.max(initial=0)),min_degree=int(counts.min()) if len(counts) else 0,
                    periodic_edges=int(np.sum(np.any(shifts!=0,axis=1))),distinct_shifts=int(len(np.unique(shifts,axis=0))),
                    shift_shape=list(shifts.shape)))
            return z
        cls.__call__=record
    original=calc.model
    def model_call(items):
        n=perf_counter_ns()
        z=meter.observe("joint_checkpoint",original,items)
        elapsed=perf_counter_ns()-n
        data={k:v.detach().cpu().numpy() for k,v in z.items() if k in ("forces","total_energy","stress")}
        meter.tape.setdefault("model_calls",[]).append(dict(ns=elapsed,dtypes={k:str(v.dtype) for k,v in data.items()},
             sha256=signature(data),n=int(len(items["pos"])),max_force=float(np.linalg.norm(data["forces"],axis=-1).max()) if "forces" in data else None))
        return z
    calc.model=model_call
    fn=calc.calculate
    def rec(*a,**kw):
        atoms=a[0] if a else kw.get("atoms")
        if atoms is not None and len(meter.tape.get("states",[]))<24:
            meter.tape.setdefault("states",[]).append(dict(numbers=atoms.numbers,positions=atoms.positions.copy(),cell=np.array(atoms.cell),
                pbc=atoms.pbc.astype(int),requested=list(a[1] if len(a)>1 else kw.get("properties",[]))))
        return fn(*a,**kw)
    calc.calculate=rec
    return dict(calculator=type(calc).__name__,transforms=[type(t).__name__ for t in calc.transforms],device=str(calc.device),
                model_path=getattr(calc,"model_path",None),model_kind=type(original).__name__)
