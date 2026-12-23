"""Ordered terms from the frozen SLICES objective, with piecewise derivatives."""
import numpy as np


class Stage2Residual:
    metric_groups = {1: [0, 0, 0], 21: [0, 1, 1], 22: [0, 1, 0], 23: [0, 0, 1], 3: [0, 1, 2]}

    def __init__(self, native, args):
        self.native = native
        self.args = args
        (self.ndim, order, target, indices, weights, self.cycle, self.inverse, self.nodes, self.shortest,
         self.spanning, pairs, pair_lj, covered_lj, covered_strength, uncovered_strength,
         self.scaled_lattice, _, angle_weight, repulsion, self.lattice_type, self.standard) = args
        self.order = int(order)
        self.decoder = native.__self__
        self.groups = np.asarray(self.metric_groups[self.lattice_type])
        self.metric_variables = int(max(self.groups)) + 1
        self.edge_i, self.edge_j = np.asarray(indices)
        self.target = target[self.edge_i, self.edge_j]
        self.bond = self.edge_i == self.edge_j
        self.bond_i = self.edge_i[self.bond]
        w = np.where(self.bond, 1.0, angle_weight * np.asarray(weights))
        if min(covered_strength, uncovered_strength, w.min()) < 0:
            raise ValueError("Stage 2 needs nonnegative terms to have these residuals")
        self.fit_w = np.sqrt(w)
        self.covered = np.array([covered_lj[i][1] for i in self.bond_i]) if covered_strength else np.array([])
        self.covered_scale = 2.0 * np.sqrt(covered_strength)
        self.pairs = np.asarray(pairs, dtype=int).reshape(-1, 2) if repulsion else np.empty((0, 2), dtype=int)
        self.pair_lj = np.asarray(pair_lj, dtype=float).reshape(-1, 2) if repulsion else np.empty((0, 2))
        self.uncovered_scale = 2.0 * np.sqrt(uncovered_strength)
        self.value_calls = self.jac_calls = self.native_calls = 0
        self.jac_setup = None

    def terms(self, x, derivatives=False):
        self.value_calls += 1
        metric, cocycle = self.decoder.convert_params(x, self.ndim, self.order - 1, self.lattice_type, self.standard)
        periodic = np.concatenate((self.cycle, cocycle)) if cocycle is not None else self.cycle
        arcs = self.inverse @ periodic
        inner = (arcs @ metric) @ arcs.T
        gram = inner[self.edge_i, self.edge_j]
        residual = [self.fit_w * (gram - self.target)]
        clamped_bond = np.empty(0, dtype=bool)
        clamped_pair = active = np.empty(0, dtype=bool)
        if self.covered.size:
            squared = gram[self.bond]
            clamped_bond = squared <= 1e-10
            residual.append(self.covered_scale * (self.covered / np.sqrt(np.maximum(squared, 1e-10)))**6)
        if self.pairs.size:
            cart = self.decoder.get_coordinates(arcs, self.nodes, self.shortest, self.spanning) @ self.scaled_lattice
            i, j = self.pairs.T
            vector = cart[i] - cart[j]
            dist = np.sqrt(np.sum(vector * vector, axis=1))
            clamped_pair = dist <= 1e-8
            bounded = np.maximum(dist, 1e-8)
            active = bounded < self.pair_lj[:, 0]
            pair_r = np.zeros(len(self.pairs))
            pair_r[active] = self.uncovered_scale * (self.pair_lj[active, 1] / bounded[active])**6
            residual.append(pair_r)
        r = np.concatenate(residual)
        signature = np.concatenate((clamped_bond, clamped_pair, active)).tobytes()
        if not derivatives:
            return r, signature, int(active.sum()), None

        self.jac_calls += 1
        if self.jac_setup is None:
            da = np.zeros((x.size, *arcs.shape))
            for n in range(self.metric_variables,x.size):
                node, axis = divmod(n-self.metric_variables,self.ndim)
                da[n,:,axis] = self.inverse[:,len(self.cycle)+node]
            if self.pairs.size:
                dcart = np.asarray([self.decoder.get_coordinates(a,self.nodes,self.shortest,self.spanning)
                                     @ self.scaled_lattice for a in da])
                dcart = dcart[:,i,:] - dcart[:,j,:]
            else:
                dcart = np.empty((x.size,0,3))
            self.jac_setup = da,dcart
        da,dcart = self.jac_setup
        left, right = arcs[self.edge_i], arcs[self.edge_j]
        dgram = np.einsum("vki,ki->kv",da[:,self.edge_i,:],right @ metric)
        dgram += np.einsum("vki,ki->kv",da[:,self.edge_j,:],left @ metric)
        for g in range(self.metric_variables):
            idx = (self.groups==g).astype(float)
            partial = metric * (idx[:,None]+idx[None,:]) / (2*x[g])
            dgram[:,g] = np.einsum("ki,ki->k",left @ partial,right)
        jac = [self.fit_w[:,None] * dgram]
        if self.covered.size:
            dr = np.where(clamped_bond,0.,-3*residual[1]/np.maximum(squared,1e-10))
            jac.append(dr[:,None]*dgram[self.bond])
        if self.pairs.size:
            dr = np.where(active & ~clamped_pair,-6*pair_r / bounded**2,0.)
            jac.append(dr[:,None]*np.einsum("vik,ik->iv",dcart,vector))
        return r,signature,int(active.sum()),np.concatenate(jac)

    def fun(self, x):
        return self.terms(x)[0]

    def jac(self, x):
        return self.terms(x, derivatives=True)[3]

    def scalar(self, x):
        self.native_calls += 1
        return float(self.native(x, *self.args))
