"""Index historic reports while preserving the first re-runnable evidence links."""
from hashlib import sha256
from pathlib import Path
import re
from periodic import ARCHIVE, EXPS, ROOT, save

TERMS=re.compile(r"\bSTOP\b|mask(?:ed|ing)?|graph editor|edit model|edge replacement|图编辑|单边替换|周期图|重构",re.I)


def inspect(path):
    return {str(f.relative_to(EXPS.parent)):dict(sha256=sha256(f.read_bytes()).hexdigest(),
        relevant=[line.strip()[:280] for line in f.read_text().splitlines() if TERMS.search(line)][:7])
        for f in sorted(path.glob("*.md"))}


def main():
    waves={f"W{i:02d}":{**inspect(EXPS/f"innovation2-cross-wave{i}"/"reports"),
          **inspect(EXPS/f"innovation2-cross-wave{i}")} for i in range(1,41)}
    q={f"Q{i:02d}":inspect(EXPS/(f"innovation2-q{i:02d}" if i!=1 else "innovation2-q01-oracle")/"reports") for i in (1,7,8,9,10)}
    p={f"P{i}":{**inspect(parent),**inspect(parent/"reports")} for i in range(120,126)
          for parent in ARCHIVE.glob(f"P{i}_*")}
    assert all(waves.values()) and all(q.values()) and all(p.values()), [name for series in (waves,q,p) for name,records in series.items() if not records]
    save(ROOT/"raw/history-index.json",dict(waves=waves,q_reports=q,p_reports=p,
         absent_standalone=["Q02","Q03","Q04","Q05","Q06"]))
    print({name:sum(map(len,bucket.values())) for name,bucket in (("waves",waves),("q",q),("p",p))})

if __name__=="__main__":
    main()
