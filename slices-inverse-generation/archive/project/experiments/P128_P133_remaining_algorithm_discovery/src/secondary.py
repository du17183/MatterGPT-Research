"""Compute small descriptive paired summaries without refitting any models."""
from collections import defaultdict

import torch

from common import HOME, dump, journal
from fit import comparisons


def main():
    torch.set_num_threads(1)
    jobs=[
        (HOME/"I15","fixed_force_descriptive.json","ForceGD",("Stage1","Stage2","ForceEnergy")),
        (HOME/"I07/independent_first_step","ordinary_first_descriptive.json","OrdinaryFirst",("Stage1","Transformer","EquivGNN")),
    ]
    for folder,out,candidate,arms in jobs:
        results=defaultdict(list)
        for r in journal(folder/"endpoint_metrics.jsonl"):
            results[r["arm"]].append(r)
        payload={"arm":candidate,"comparisons":{a:comparisons(results[candidate],results[a]) for a in arms},
                 "interpretation":"secondary, same frozen endpoints and no refitting"}
        dump(folder/out,payload)


if __name__=="__main__":
    main()
