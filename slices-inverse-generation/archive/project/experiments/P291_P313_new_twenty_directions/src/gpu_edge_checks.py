"""Empty-mask, tie, singleton and skew-cell checks in the CUDA implementations."""
from itertools import product
from math import ceil
import json
import numpy as np
import torch
from pymatgen.core import Lattice
from gpu_i07 import ROOT,load_function
from runtime_pilots import process_row,philox

@torch.inference_mode()
def main():
    torch.cuda.set_device(0)
    samples=load_function(ROOT/"build/new_kernels.cubin","fused_sampling")
    direct=load_function(ROOT/"build/fast_sample.cubin","cdf_legal")
    z=torch.zeros((4,183),device="cuda",dtype=torch.float32)
    legal=torch.zeros_like(z,dtype=torch.bool)
    legal[1,182]=True
    legal[2,[4,9,30,150]]=True
    legal[3,[0,182]]=True
    z[3,0]=-75.
    u=torch.tensor([.5,.999999,.61,.001],device="cuda",dtype=torch.float64)
    p=torch.empty_like(z)
    out=torch.empty(4,device="cuda",dtype=torch.int32)
    args=lambda: (z,legal,u,p,out,4)
    direct(4,256,args())
    assert out.tolist()==[-1,182,30,182] and p[0].sum().item()==0
    samples(4,256,(*args(),2,int(np.float32(.9).view(np.int32)),int(np.float32(1.).view(np.int32))))
    assert out.tolist()==[-1,182,9,182] and p[0].sum().item()==0
    for i in range(4):
        choose,dist=process_row(z[i].cpu().numpy(),legal[i].cpu().numpy(),float(u[i]),k=2,p=.9)
        assert choose==int(out[i]) and np.max(np.abs(dist-p[i].cpu().numpy()))<1e-6
    phil=load_function(ROOT/"build/new_kernels.cubin","philox_words")
    key=torch.zeros(1,device="cuda",dtype=torch.int64)
    counter=torch.zeros(1,device="cuda",dtype=torch.int32)
    result=torch.empty_like(counter)
    phil(1,32,(key,counter,result,1))
    assert int(result)&0xffffffff==0x6627e8d5==philox(0,0)
    cell=np.array([[1.,0,0],[4.,.6,0],[0,0,2.]])
    point=np.array([.45,.49,.1])
    transform=np.array([[1,0,0],[1,1,0],[0,0,1]])
    converted=point@np.linalg.inv(transform)
    cases=[]
    for c,f in [(cell,point),(cell,point+[21,-13,2]),(transform@cell,converted)]:
        df=f-np.rint(f)
        b=ceil(np.linalg.norm(df@c)*np.linalg.norm(np.linalg.inv(c),ord="fro")+.5)
        distance=Lattice(c).get_distance_and_image(np.zeros(3),df)[0]
        arrs=[torch.as_tensor(v,device="cuda") for v in (df,c,np.asarray([b],dtype=np.int32))]
        ans=torch.empty(1,dtype=torch.float64,device="cuda")
        fn=load_function(ROOT/"build/new_kernels.cubin","periodic_norm")
        fn(1,32,(*arrs,ans,1))
        approx=float(np.linalg.norm((df+np.array(list(product(range(-1,2),repeat=3))))@c,axis=1).min())
        assert abs(distance-float(ans))<1e-9
        cases.append(dict(bound=b,cpu=distance,gpu=float(ans),naive_27=approx))
    assert max(c["gpu"] for c in cases)-min(c["gpu"] for c in cases)<1e-9
    assert cases[0]["naive_27"]>cases[0]["gpu"]+1e-6
    (ROOT/"P310_J18/edge_cases_gpu.json").write_text(json.dumps(dict(mask_boundary="PASS",
        rng_known_answer="0x6627e8d5",periodic_gauge=cases,
        coverage="uniform near 0 and near 1; all masked; ties; periodic shifts and unimodular shear"),indent=2)+"\n")
if __name__=="__main__":main()
