"""Seal W42 new development compositions before looking at output quality."""
from locations import ROOT,EXPS,read,save,sys
from build_dataset import historic_exposure
from periodic import key
sys.path.insert(0,str(EXPS/"innovation2-cross-wave1/src"))
import seal_live


def main():
    seal_live.ROOT=ROOT
    seal_live.RNG=420096371
    seal_live.BLOCKS=("dev-a","dev-b","dev-c")
    fallback=seal_live.exclusions
    exposure=set().union(*historic_exposure().values())
    seal_live.exclusions=lambda vocab:fallback(vocab)|exposure
    seal_live.main()
    seal=read(ROOT/"config/live-seal.json")
    arms=["a0","a1","a2","a3","a4"]
    keys=set()
    for i,(name,block) in enumerate(seal["rosters"].items()):
        formulas={key(r["raw"]) for r in read(ROOT/"config"/f"roster-{name}.json")}
        assert len(formulas)==8 and not formulas & (exposure|keys)
        keys.update(formulas)
        block["seeds"]=[42008083+114139*i,42012319+114139*i]
        block["order"]=[arms[(j+2*i+k)%5] for k in range(2) for j in range(5)]
    assert len(keys)==24
    seal.update(b3_budget=720,development_only=True,comparison_policy_version="one-edited-slot-only-if-no-edit-selected")
    save(ROOT/"config/live-seal.json",seal)
    print("sealed",len(keys),"targets",flush=True)


if __name__=="__main__":
    main()
