"""Frozen Stage 2 residual and analytic Jacobian over independent crystals."""
from dataclasses import dataclass
import numpy as np
import torch

from stage2_residual import Stage2Residual


@dataclass
class Packet:
    state: dict
    exact: Stage2Residual

    def __post_init__(self):
        x = self.state["x0"]
        m = self.exact
        m.terms(x, derivatives=True)
        da, dcart = m.jac_setup
        arc0 = m.inverse[:, :len(m.cycle)] @ m.cycle
        v0 = (m.decoder.get_coordinates(arc0, m.nodes, m.shortest, m.spanning) @ m.scaled_lattice)
        row_i, row_j = m.pairs.T
        n = len(x)
        ms = m.standard
        corr = ms / np.sqrt(np.outer(ms.diagonal(), ms.diagonal()))
        ind = np.eye(n)[m.groups]
        self.arrays = dict(
            left=arc0[m.edge_i], right=arc0[m.edge_j],
            dl=da[:, m.edge_i].transpose(1, 2, 0), dr=da[:, m.edge_j].transpose(1, 2, 0),
            target=m.target, weight=m.fit_w, coeff=ind, corr=corr,
            bond=np.flatnonzero(m.bond)[:len(m.covered)], covered=m.covered,
            covered_scale=np.full(len(m.covered), m.covered_scale),
            v0=v0[row_i] - v0[row_j], dv=dcart.transpose(1, 2, 0),
            cutoff=m.pair_lj[:, 0], sigma=m.pair_lj[:, 1],
            pair_scale=np.full(len(m.pairs), m.uncovered_scale),
            x=x, lo=self.state["lo"], hi=self.state["hi"], var=np.ones(n),
        )
        self.shape = (len(x), len(m.target), len(m.covered), len(m.pairs))


class Batch:
    def __init__(self, packets, dtype, device):
        arrays = [p.arrays for p in packets]
        self.metric_count = [p.exact.metric_variables for p in packets]
        self.shape = [p.shape for p in packets]
        for key in arrays[0]:
            sources = [a[key] for a in arrays]
            shape = tuple(max(x.shape[i] for x in sources) for i in range(sources[0].ndim))
            pad = 1 if key == "x" else 0
            box = np.full((len(arrays), *shape), pad, dtype=np.int64 if key == "bond" else np.float64)
            for row, src in enumerate(sources):
                k = (row, *(slice(0, length) for length in src.shape))
                box[k] = src
            setattr(self, key, torch.as_tensor(box, dtype=torch.long if key == "bond" else dtype, device=device))

    def select(self, rows):
        selected=type(self).__new__(type(self))
        for name,value in self.__dict__.items():
            if torch.is_tensor(value):
                setattr(selected,name,value[rows])
        return selected

    def eval(self, x):
        point = x[:, None, :, None]
        left = self.left + (self.dl @ point).squeeze(-1)
        right = self.right + (self.dr @ point).squeeze(-1)
        metric_axis = (self.coeff @ x.unsqueeze(-1)).squeeze(-1)
        scale = metric_axis.sqrt()
        metric = (scale[:, :, None] * scale[:, None, :]) * self.corr
        lmetric, rmetric = left @ metric, right @ metric
        gram = (lmetric * right).sum(-1)
        diff = (gram - self.target) * self.weight
        temp = 0.5 * metric[:, :, :, None] * (
            self.coeff[:, :, None, :] + self.coeff[:, None, :, :])
        metric_deriv = temp / x.clamp_min(torch.finfo(x.dtype).tiny)[:, None, None, :]
        jgram = (rmetric.unsqueeze(-2) @ self.dl).squeeze(-2) + (lmetric.unsqueeze(-2) @ self.dr).squeeze(-2)
        cross = left[:, :, :, None] * right[:, :, None, :]
        jgram = jgram + cross.flatten(2) @ metric_deriv.flatten(1, 2)
        jdiff = jgram * self.weight.unsqueeze(-1)
        bond = gram.gather(1, self.bond)
        bond_clamp = bond.clamp_min(1e-10)
        rep1 = self.covered_scale * (self.covered * bond_clamp.rsqrt()).pow(6)
        drep1 = torch.where(bond > 1e-10, -3 * rep1 / bond_clamp, 0)
        jrep1 = drep1.unsqueeze(-1) * jgram.gather(1, self.bond.unsqueeze(-1).expand(-1, -1, x.shape[1]))
        vec = self.v0 + (self.dv @ point).squeeze(-1)
        dist = vec.square().sum(-1).sqrt()
        bounded = dist.clamp_min(1e-8)
        active = bounded < self.cutoff
        rep2 = torch.where(active, self.pair_scale * (self.sigma / bounded).pow(6), 0)
        drep2 = torch.where(active & (dist > 1e-8), -6 * rep2 / bounded.square(), 0)
        jrep2 = drep2.unsqueeze(-1) * (vec.unsqueeze(-2) @ self.dv).squeeze(-2)
        residual = torch.cat((diff, rep1, rep2), dim=1)
        jac = torch.cat((jdiff, jrep1, jrep2), dim=1)
        margin = torch.where(self.cutoff > 0, (bounded - self.cutoff).abs(), torch.inf)
        signature = torch.cat(((bond <= 1e-10) & (self.covered > 0), (dist <= 1e-8) & (self.cutoff > 0), active), 1)
        return residual, jac, signature, margin

    def unpad(self, item, residual, jac):
        n, g, b, p = self.shape[item]
        gram_rows = self.target.shape[1]
        bond_rows = self.bond.shape[1]
        keep = np.r_[0:g, gram_rows:gram_rows+b, gram_rows+bond_rows:gram_rows+bond_rows+p]
        return residual[item, keep], jac[item, keep, :n]


def projected(x, gradient, lo, hi):
    return (((x <= lo + 1e-9) & (gradient >= 0)) |
            ((x >= hi - 1e-9) & (gradient <= 0)) | (hi <= lo))


def solve(batch, proposal=None, linear="chol", steps=80, mode="fp64", full_check=4, compact=False):
    """Independent projected LM with lane-specific acceptance, trust, and stop state."""
    x = batch.x.clone()
    damp = torch.full_like(x[:, :1], 1e-3)
    trust = torch.full_like(damp, .4)
    done = torch.zeros_like(damp, dtype=torch.bool)
    iterations = torch.zeros_like(damp, dtype=torch.long)
    fallback = torch.zeros_like(iterations)
    check_count = torch.zeros_like(iterations)
    rejects = torch.zeros_like(iterations)
    crosses = torch.zeros_like(iterations)
    singular_steps = 0
    abs_error_count = torch.zeros_like(iterations)
    branch_risk_count = torch.zeros_like(iterations)
    r, jac64, sig, margin = batch.eval(x)
    objective = r.square().sum(1, keepdim=True)
    initial = objective.clone()
    dtype=batch.x.dtype
    absolute=torch.arange(len(x),device=x.device)
    resolved=[]
    for iteration in range(steps):
        gradient = (jac64.mT @ r.unsqueeze(-1)).squeeze(-1)
        fixed = projected(x, gradient, batch.lo, batch.hi)
        projected_gradient = gradient.masked_fill(fixed, 0).abs().amax(1, keepdim=True)
        done |= (projected_gradient <= 1e-7 * (1 + objective.sqrt()))
        active = ~done
        if not bool(active.any()):
            break
        if compact and iteration % 8 == 0 and bool(done.any()):
            remove=done.flatten()
            keep=~remove
            resolved.append((absolute[remove],x[remove],initial[remove],objective[remove],iterations[remove],
                             rejects[remove],fallback[remove],check_count[remove],crosses[remove],
                             abs_error_count[remove],branch_risk_count[remove],projected_gradient[remove],done[remove]))
            absolute,x,initial,objective,iterations,rejects,fallback,check_count,crosses,abs_error_count,branch_risk_count,done = (
                item[keep] for item in (absolute,x,initial,objective,iterations,rejects,fallback,check_count,crosses,abs_error_count,branch_risk_count,done))
            r,jac64,sig,margin,damp,trust,fixed,active=(
                item[keep] for item in (r,jac64,sig,margin,damp,trust,fixed,active))
            batch=batch.select(keep)
            if proposal is not None:
                proposal=proposal.select(keep)
        iterations += active.int()
        if proposal is None:
            j, rr = jac64, r
            use_native = active
        else:
            small_r, small_j, small_sig, small_margin = proposal.eval(x.float())
            norms = small_j.square().sum(1).sqrt().masked_fill(fixed, torch.inf)
            ratio = norms.masked_fill(fixed, 0).amax(1, keepdim=True) / norms.amin(1, keepdim=True).clamp_min(1e-20)
            basic = (~torch.isfinite(small_j).all((1,2))[:, None] | (ratio > 1e3))
            branch = (small_sig != sig).any(1, keepdim=True) | (
                torch.cat((margin,small_margin.double()),1).amin(1,keepdim=True) < 1e-4 if margin.shape[1] else
                torch.zeros_like(basic))
            discrepancy = ((small_r.double().square().sum(1,keepdim=True)-objective).abs() >
                           5e-7 * (1 + objective)) | ((small_j.double()-jac64).square().sum((1,2)).sqrt()[:,None] >
                           1e-6 * (1 + jac64.square().sum((1,2)).sqrt()[:,None]))
            abs_error_count += (active & discrepancy).int()
            branch_risk_count += (active & branch).int()
            guards = {"fixed": basic | (iteration >= 12), "periodic":basic | (iteration % full_check == 0),
                      "error":basic | discrepancy, "branch":basic | branch,
                      "joint":basic | branch | discrepancy, "checked":basic | branch,
                      "guarded":basic | branch | discrepancy | ((rejects >= 5) & (trust < 1e-4))}
            unstable = guards[mode]
            use_native = active & unstable
            fallback += use_native.int()
            j = torch.where(use_native.unsqueeze(-1), jac64, small_j.double())
            rr = torch.where(use_native, r, small_r.double())
        j = j.masked_fill(fixed.unsqueeze(1), 0)
        diagonal = (j.square().sum(1).clamp_min(1e-8) * damp).masked_fill(fixed, 1.)
        rhs = -rr.unsqueeze(-1)
        if linear in ("chol","mixed_refine"):
            normal = j.mT @ j + torch.diag_embed(diagonal)
            b = j.mT @ rhs
            if linear == "mixed_refine":
                chol, info = torch.linalg.cholesky_ex(normal.float())
                step64 = torch.cholesky_solve(b.float(),chol).double()
                for _ in range(2):
                    correction = b - normal @ step64
                    step64 += torch.cholesky_solve(correction.float(),chol).double()
                step = step64.squeeze(-1)
                bad_linsys = (b-normal@step64).norm(dim=1).squeeze(-1) > 1e-8*(1+b.norm(dim=1).squeeze(-1))
                info = info + bad_linsys.int()
            else:
                chol, info = torch.linalg.cholesky_ex(normal)
                step = torch.cholesky_solve(b,chol).squeeze(-1)
            bad = (info != 0) | ~torch.isfinite(step).all(1)
            if bool((bad[:,None] & active).any()):
                singular_steps += int((bad[:,None] & active).sum())
                question = torch.cat((j[bad], torch.diag_embed(diagonal[bad].sqrt())), dim=1)
                response = torch.cat((rhs[bad], torch.zeros_like(step[bad, :, None])), dim=1)
                u, s, vh = torch.linalg.svd(question, full_matrices=False)
                inv = torch.where(s > s[:, :1]*1e-12, s.reciprocal(), 0.)
                step[bad] = (vh.mT @ (inv.unsqueeze(-1) * (u.mT @ response))).squeeze(-1)
        else:
            question = torch.cat((j, torch.diag_embed(diagonal.sqrt())), 1)
            response = torch.cat((rhs, torch.zeros_like(x.unsqueeze(-1))), 1)
            if linear == "qr":
                q, upper = torch.linalg.qr(question)
                step = torch.linalg.solve_triangular(upper, q.mT @ response, upper=True).squeeze(-1)
            else:
                u, s, vh = torch.linalg.svd(question, full_matrices=False)
                inv = torch.where(s > s[:, :1]*1e-12, s.reciprocal(), 0.)
                step = (vh.mT @ (inv.unsqueeze(-1) * (u.mT @ response))).squeeze(-1)
        step = step.masked_fill(fixed | done, 0)
        step *= (trust / step.norm(dim=1, keepdim=True).clamp_min(1e-30)).clamp_max(1)
        trial = (x + step).maximum(batch.lo).minimum(batch.hi)
        clipped = trial - x
        predicted = objective - (r + (jac64 @ clipped.unsqueeze(-1)).squeeze(-1)).square().sum(1, keepdim=True)
        r2, j2, sig2, margin2 = batch.eval(trial)
        check_count += active.int()
        f2 = r2.square().sum(1, keepdim=True)
        rho = (objective - f2) / predicted.clamp_min(1e-30)
        accepted = active & (f2 < objective) & (predicted > 0) & (rho >= 1e-4) & torch.isfinite(f2)
        crosses += (accepted & (sig2 != sig).any(1, keepdim=True)).int()
        rejects += (active & ~accepted).int()
        very_good = accepted & (rho > .75)
        damp = torch.where(very_good, damp*.55, torch.where(accepted, damp, damp*4)).clamp(1e-10, 1e12)
        trust = torch.where(very_good, trust*1.75, torch.where(accepted, trust, trust*.5)).clamp(1e-12, 50.)
        tiny_descent = (objective-f2).abs() < 1e-11 * (1+objective)
        done |= (accepted & tiny_descent & (clipped.abs().amax(1, keepdim=True) <= 1e-6)) | (trust <= 1e-11)
        x, r, jac64 = torch.where(accepted, trial, x), torch.where(accepted, r2, r), torch.where(accepted.unsqueeze(-1), j2, jac64)
        sig, margin = torch.where(accepted, sig2, sig), torch.where(accepted, margin2, margin)
        objective = torch.where(accepted, f2, objective)
    g = (jac64.mT @ r.unsqueeze(-1)).squeeze(-1)
    pg = g.masked_fill(projected(x,g,batch.lo,batch.hi),0).abs().amax(1,keepdim=True)
    resolved.append((absolute,x,initial,objective,iterations,rejects,fallback,check_count,crosses,
                    abs_error_count,branch_risk_count,pg,done))
    order=torch.cat([r[0] for r in resolved]).argsort()
    fields=[torch.cat([r[k] for r in resolved])[order] for k in range(1,len(resolved[0]))]
    names=("initial","objective","iterations","rejected","precision_fallback","fp64_checks",
           "branch_crossings","error_risk","branch_risk","projected_gradient","internal_stop")
    data=dict(zip(names,fields[1:]))
    if dtype!=torch.float64:
        data["fp64_checks"]=torch.zeros_like(data["fp64_checks"])
    return fields[0], {key:value.reshape(-1).detach().cpu().numpy() for key,value in data.items()}, singular_steps


class Ragged:
    """Pack active rows and their variable spans without padding graph or Jacobian rows."""

    def __init__(self, items, dtype, device):
        def tensor(data, index=False):
            return torch.as_tensor(data,dtype=torch.long if index else dtype,device=device)
        offset=np.r_[0,np.cumsum([p.shape[0] for p in items])]
        row_offsets={index:np.r_[0,np.cumsum([p.shape[index] for p in items])] for index in (1,2,3)}
        self.nvar=np.diff(offset)
        xs=[p.arrays for p in items]
        self.x=tensor(np.concatenate([p["x"] for p in xs]))
        self.axis=tensor(np.stack([p.exact.groups+offset[i] for i,p in enumerate(items)]),True)
        self.corr=tensor(np.stack([a["corr"] for a in xs]))
        owners={}
        for key,index in (("gram",1),("covered",2),("pair",3)):
            lengths=np.diff(row_offsets[index])
            nvar=np.repeat(self.nvar,lengths)
            row_owner=np.repeat(np.arange(len(items)),lengths)
            jac_row=np.repeat(np.arange(len(row_owner)),nvar)
            jac_var=np.concatenate([np.tile(np.arange(offset[i],offset[i+1]),q) for i,q in enumerate(lengths)])
            owners[key]=(tensor(row_owner,True),tensor(jac_row,True),tensor(jac_var,True))
        (self.gram_owner,self.gram_row,self.gram_var)=owners["gram"]
        (self.bond_owner,self.bond_row,self.bond_var)=owners["covered"]
        (self.pair_owner,self.pair_row,self.pair_var)=owners["pair"]
        for name in ("left","right","target","weight","covered","covered_scale","v0","cutoff","sigma","pair_scale"):
            setattr(self,name,tensor(np.concatenate([r[name] for r in xs])))
        for name in ("dl","dr","dv"):
            setattr(self,name,tensor(np.concatenate([r[name].transpose(0,2,1).reshape(-1,3) for r in xs])))
        self.bond=tensor(np.concatenate([row_offsets[1][i]+r["bond"] for i,r in enumerate(xs)]),True)
        gram_sizes=np.repeat(self.nvar,np.diff(row_offsets[1]))
        gram_jac_offsets=np.r_[0,np.cumsum(gram_sizes)]
        bond_jac=np.concatenate([np.arange(gram_jac_offsets[int(gr)],gram_jac_offsets[int(gr)+1])
                                 for gr in self.bond.tolist()]) if self.bond.numel() else np.empty(0,dtype=np.int64)
        self.bond_jac=tensor(bond_jac,True)

    def eval(self,x):
        metric_scale=x[self.axis].sqrt()
        metrics=metric_scale[:,:,None]*metric_scale[:,None,:]*self.corr
        lr=self.left + torch.zeros_like(self.left).index_add_(0,self.gram_row,self.dl*x[self.gram_var,None])
        rr=self.right + torch.zeros_like(self.right).index_add_(0,self.gram_row,self.dr*x[self.gram_var,None])
        metric=metrics[self.gram_owner]
        lmetric=(lr[:,None,:]@metric).squeeze(1)
        rmetric=(rr[:,None,:]@metric).squeeze(1)
        gram=(lmetric*rr).sum(1)
        row=self.gram_row
        axis_for_var=self.gram_var[:,None]==self.axis[self.gram_owner[row]]
        active_axes=axis_for_var[:,:,None]+axis_for_var[:,None,:].to(dtype=x.dtype)
        derivative=(metric[row]*active_axes)*.5/x[self.gram_var,None,None].clamp_min(torch.finfo(x.dtype).tiny)
        g_jac=((lmetric[row]*self.dr).sum(1)+(rmetric[row]*self.dl).sum(1)
               +((lr[row,None,:]@derivative).squeeze(1)*rr[row]).sum(1))
        bs=gram[self.bond]
        bounded=bs.clamp_min(1e-10)
        b_r=self.covered_scale*(self.covered*bounded.rsqrt()).pow(6)
        b_j=torch.where(bs>1e-10,-3*b_r/bounded,0)[self.bond_row]*g_jac[self.bond_jac]
        vec=self.v0+torch.zeros_like(self.v0).index_add_(0,self.pair_row,self.dv*x[self.pair_var,None])
        dist=vec.square().sum(1).sqrt()
        safe=dist.clamp_min(1e-8)
        active=safe<self.cutoff
        p_r=torch.where(active,self.pair_scale*(self.sigma/safe).pow(6),0)
        p_j=torch.where(active & (dist>1e-8),-6*p_r/safe.square(),0)[self.pair_row]*(vec[self.pair_row]*self.dv).sum(1)
        residuals=(self.weight*(gram-self.target),b_r,p_r)
        vals=(self.weight[row]*g_jac,b_j,p_j)
        return residuals,vals,(bs<=1e-10,dist<=1e-8,active)
