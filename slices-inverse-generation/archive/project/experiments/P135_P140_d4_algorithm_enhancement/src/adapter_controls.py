"""Two specified counterfactual control arms from the verified shared cached teacher."""
from concurrent.futures import ProcessPoolExecutor
import torch
import adapters as a
from shared import DATA, read, sha

def run(mode):
    return a.fit_arm(mode), a.sample(mode)

if __name__ == "__main__":
    torch.set_num_threads(1)
    a.CACHED = torch.load(DATA / "teacher_legal_logits.pt", map_location="cpu", weights_only=True)
    dp, rf, by = a.label_options()
    base = read(DATA / "preference_train_input_ids.json")
    assert dp == base["pref"] and rf == base["rft"]
    a.PREF, a.REWARD = a.rows_for(dp, rf, by, a.CACHED)
    print("teacher", sha(DATA/"teacher_legal_logits.pt"),len(a.PREF),len(a.REWARD), flush=True)
    with ProcessPoolExecutor(max_workers=2) as pool:
        print(list(pool.map(run, ("SetWeightedDPO", "DiversityRFT"))), flush=True)
