"""Independent CPU GFN-FF singlepoint check; never plugged into Stage2."""
import subprocess,sys
from concurrent.futures import ThreadPoolExecutor
from time import perf_counter,process_time
from pathlib import Path
import numpy as np
from common import A,PRE,rows,sh,dump,jd,out
def worker(case,path):
    from slices._vendor.gfnff.calculator import GFNFFCalculator
    from slices.gfnff_helper import _selected_params
    from ase.units import Bohr
    from pymatgen.core import Structure
    p=Path(path);s=Structure.from_file(p)
    z=np.array([site.specie.Z for site in s],dtype=np.int32)
    xyz=np.asarray(s.cart_coords/Bohr)
    l=np.asarray(s.lattice.matrix/Bohr)
    _,param=_selected_params()
    t=perf_counter();cpu=process_time()
    records=[]
    with GFNFFCalculator(z,xyz,lattice=l,npbc=3,printlevel=0) as calc:
        init=perf_counter()-t
        rng=np.random.default_rng(343347)
        def sp(pos):
            a=perf_counter();ans=calc.singlepoint(z,pos,lattice=l);return ans,perf_counter()-a
        (e,g,stress),ref_s=sp(xyz)
        (e2,g2,_),re_e=sp(xyz)
        for j in range(3):
            d=rng.normal(size=g.shape);d/=np.linalg.norm(d)
            analytic=np.sum(g*d)
            for h in (1e-3,1e-4,1e-5):
                (ep,_,_),tp=sp(xyz+h*d)
                (em,_,_),tm=sp(xyz-h*d)
                df=(ep-em)/(2*h)
                records.append(dict(case_id=case,sha=sh(p),n=len(z),periodic_axes=3,direction=j,step_bohr=h,energy_Eh=e,
                      analytical_Eh_per_Bohr=float(analytic),central_Eh_per_Bohr=float(df),absolute_error=float(abs(df-analytic)),
                      relative_error=float(abs(df-analytic)/max(abs(df),1e-12)),force_max_Eh_Bohr=float(np.linalg.norm(g,axis=1).max()),
                      stress_norm_Eh=float(np.linalg.norm(stress)),constructor="xyz_initialized_stock_gfnff",init_s=init,joint_s=ref_s,fd_2_joint_s=tp+tm,
                      same_repeat=bool(e==e2 and np.array_equal(g,g2)),cpu_at_end_s=process_time()-cpu))
    dump(Path.cwd()/"receipt.json",records)
def main():
    pool=rows(PRE/"P314_p96_source_and_runtime_audit/P314_Endpoint_Profile.csv")
    fast=sorted([r for r in pool if r["status"]=="UNIQUE_CIF" and r["structure_path"]],key=lambda r:(int(r["n"]),r["case_id"]))
    rs=fast[:2]+[next(r for r in fast if int(r["n"])>=8)]
    def call(r):
        dst=A/"vendor_retry"/r["case_id"];dst.mkdir(parents=True,exist_ok=False)
        with (dst/"run.log").open("w") as f:
            try:
                v=subprocess.run([sys.executable,str(Path(__file__).absolute()),"worker",r["case_id"],r["structure_path"]],cwd=dst,stdout=f,
                  stderr=subprocess.STDOUT,timeout=110)
                if v.returncode!=0:return [dict(case_id=r["case_id"],status="NATIVE_ERROR",exit=v.returncode)]
            except subprocess.TimeoutExpired:return [dict(case_id=r["case_id"],status="TIMEOUT")]
        return jd(dst/"receipt.json")
    with ThreadPoolExecutor(max_workers=3) as e:res=[a for b in e.map(call,rs) for a in b]
    out(A/"P343_Vendor_Singlepoint_Probe.csv",res)
    print("GFN CPU probe",len(res),flush=True)
if __name__=="__main__":
    if len(sys.argv)>1:worker(*sys.argv[2:])
    else:main()
