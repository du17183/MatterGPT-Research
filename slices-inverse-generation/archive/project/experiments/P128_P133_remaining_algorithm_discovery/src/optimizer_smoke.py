"""Check the native chart reconstruction and the solver autodiff kernels."""
import numpy as np
import torch
from scipy.optimize import fmin_l_bfgs_b

from common import HOME, journal
from optimizer import case, arguments, Objective, tensor, Update, pstep, proj
from slices.core import SLICES


def main():
    torch.set_num_threads(1)
    native=SLICES(graph_method="econnn",relax_model="none")
    all_={r["id"]:r for r in journal(HOME/"data/B_pairs.jsonl")}
    chosen=[r for r in journal(HOME/"data/solver_inputs.jsonl.gz") if r["fold"]=="validation"][:4]
    assert len(chosen)==4
    for r in chosen:
        m,x,l=case(r)
        f,y=m.analytic(x)
        assert np.isclose(f,native.func(x,*arguments(r)),rtol=1e-8,atol=1e-8)
        d,z,g=m.unpack(x)
        start=m.s@(m.c+m.t@z)
        np.testing.assert_allclose(start,np.array(all_[r["id"]]["F0"]),rtol=0,atol=1e-8)
        inp=tensor(x).requires_grad_()
        objective=Objective(m,torch)
        val=objective(inp)
        gradient=torch.autograd.grad(val,inp,create_graph=True)[0]
        np.testing.assert_allclose(gradient.detach(),y,rtol=1e-7,atol=1e-7)
        sv=torch.autograd.functional.jacobian(objective.residuals,inp,vectorize=True)
        assert sv.shape[1]==len(x) and sv.isfinite().all()
        a=Update()
        proposal=a(inp,gradient,tensor(l),m.k,"init")
        g1=torch.autograd.grad(objective(proposal),proposal,create_graph=True)[0]
        x2=proj(proposal-.2*pstep(g1,tensor(l)),tensor(l))
        objective(x2).backward()
        assert all(p.grad is not None and p.grad.isfinite().all() for p in a.parameters())
    print("native/P6 objective, chart, Jacobian and outer gradient 4/4 PASS")


if __name__=="__main__":
    main()
