"""Verify expanded BPE IDs and all frozen source fingerprints without training."""
from pathlib import Path
from core159 import DATA, MAN, ROOT, P153, csv_rows, read, sha, save
from prep import corpus

comp=read(MAN/"compression.json")
assert sha(comp["tokenizer"])==comp["tokenizer_sha"] and sha(comp["spans"])==comp["spans_sha"]
span=read(comp["spans"])
tr,va=corpus()
data=tr+va
ids=read(DATA/"tokenizers/selected_ids.json")
assert len(ids)==len(data) and set(ids)=={x["id"] for x in data}
assert all([j for ix in ids[x["id"]] for j in span[ix]]==x["tokens"] for x in data)
src=ROOT/"S0_historical_and_fairness_audit"/"Source_Identity.csv"
frozen_sources=list(csv_rows(src))
assert all(sha(r["path"])==r["sha256"] for r in frozen_sources)
source=P153/"data"/"codec_rows.jsonl.gz"
ordinary=P153/"N07_hierarchical_periodic_tokenizer"/"bpe_tokenizer.json"
assert sha(ordinary)==sha(DATA/"tokenizers/bpe383.json")
assert sha(P153/"N07_hierarchical_periodic_tokenizer"/"bpe_expansions.json")==sha(DATA/"tokenizers/spans383.json")
save(MAN/"extended_identity.json",dict(status="PASS",wide_bpe_lossless=len(data),train=len(tr),validation=len(va),
    ordinary_bpe_grid_matches_training=True,verified_source_paths=len(frozen_sources),
    data_source=str(source),data_sha256=sha(source)))
