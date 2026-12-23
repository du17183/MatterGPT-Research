"""Register 24 new downstream chemistry groups before fitting the editor."""
import sys
from collections import Counter

from build_dataset import historic_exposure
from periodic import EXPS,ROOT,key,read,save
sys.path.insert(0,str(EXPS/"innovation2-cross-wave1/src"))
import seal_live


def main():
    seal_live.ROOT=ROOT
    seal_live.RNG=410098501
    seal_live.BLOCKS=("dev-a","dev-b","dev-c")
    base=seal_live.exclusions
    historic=set().union(*historic_exposure().values())
    seal_live.exclusions=lambda vocab:base(vocab)|historic
    seal_live.main()
    sealed=read(ROOT/"config/live-seal.json")
    keys=[]
    arms=("a0","a1","a2","a3","fixed")
    for k,name in enumerate(seal_live.BLOCKS):
        row=sealed["rosters"][name]
        chem=[key(x["raw"]) for x in read(ROOT/"config"/f"roster-{name}.json")]
        assert len(chem)==8 and not set(chem)&historic
        keys.extend(chem)
        row.update(seeds=[41110023+104729*k,41113733+104729*k],
                   order=[arms[(i+2*k+j)%len(arms)] for j in range(2) for i in range(len(arms))])
    assert len(set(keys))==len(keys)==24
    sealed.update(b3_total_main=576,b3_total_including_fixed=720,development_only=True)
    save(ROOT/"config/live-seal.json",sealed)
    print("sealed",len(keys),"targets")


if __name__=="__main__":
    main()
