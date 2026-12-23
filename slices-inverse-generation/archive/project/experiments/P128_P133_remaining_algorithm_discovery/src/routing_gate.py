"""I17 admission uses already measured paths only."""
from pathlib import Path
import json
import re
import time

from common import HOME, EXP, dump
from campaign import setup


def main():
    start=time.perf_counter()
    p=setup("I17")
    sources=[HOME/f"I{i:02}"/"result.json" for i in range(5,17)]
    g={s.parent.name:json.loads(s.read_text()) for s in sources}
    def possible(r):
        geo=r.get("stage2_comparison",{})
        return (r.get("gate1") and geo and r.get("stage2_wall_ratio_descriptive",1.)<.9
                and geo["fractional_rms"]["relative"]>=-.05
                and geo["match"]["delta"]>=-.03 and geo["legality"]["delta"]>=-.03)
    candidates={name:r["stage2_wall_ratio_descriptive"] for name,r in g.items() if possible(r)}
    old=EXP/"P120_periodic_geometry_feasibility"
    found=[]
    for f in [*old.glob("*.md"),*(EXP/"P121_periodic_geometry_pilots").glob("*.md")]:
        for n,l in enumerate(f.read_text().splitlines(),1):
            if re.search(r"(?<![.\d])0(?:\.0+)?\s*%",l) and any(k in l for k in ("节省","路由","回退")):
                found.append([str(f),n,l])
    if not candidates:
        dump(p/"result.json",dict(direction="I17",gate1=False,gate2=False,status="STOP",test="NOT_RUN",
             reason="没有达到质量合同且已证明可节省端到端时间的快速路径，无可部署的 conformal 接受对象",
             prior_P120_lines=found,screened_paths=list(g),wall_s=time.perf_counter()-start))
    else:
        dump(p/"result.json",dict(direction="I17",gate1=False,gate2=False,status="CONDITIONAL GO",
             test="NOT_RUN",reason="有潜在近 Stage 2 路径，需按独立校准和同主机串行实测重建成本",
             candidates=candidates,prior_P120_lines=found,wall_s=time.perf_counter()-start))
    print("RESULT I17 STOP")

if __name__=="__main__":main()
