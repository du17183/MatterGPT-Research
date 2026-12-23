"""Fit the shared baselines once and preserve the immutable endpoint records."""
from concurrent.futures import ProcessPoolExecutor

import torch

from common import HOME, dump, journal, append
import fit
from network import Spec


def main():
    torch.set_num_threads(1)
    fit.init_data()
    shared=HOME/"shared"
    specs={"Transformer":Spec(),"GNN":Spec(route="gnn")}
    with ProcessPoolExecutor(max_workers=2) as pool:
        stats=list(pool.map(fit.start_algorithm,[(shared,name,spec,"shared",None) for name,spec in specs.items()]))
    pred=[]
    for name,spec in specs.items():
        model=fit.build_load(shared/name,spec)
        pred.extend(r | {"arm":name} for r in fit.predict(model,"discovery"))
    groups=fit.evaluate_preds(pred)
    with (shared/"learned.jsonl").open("x") as f:
        for v in groups.values():
            for x in v:append(f,x)
    fit.get_native()
    dump(shared/"baseline_cost.json",stats)


if __name__=="__main__":
    main()
