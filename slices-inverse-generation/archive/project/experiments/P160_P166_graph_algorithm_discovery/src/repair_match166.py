"""Check recovered CIFs with the frozen composition, fingerprint and structure matcher."""
from collections import defaultdict
from core166 import DATA, ROOT, read, table, sha, cohort
from pymatgen.core import Structure
from geometry38 import profile
from metrics111 import same_comp
from reference65 import matcher, pair


folder = next(ROOT.glob("P163_N17_*"))
work = DATA/"repair_evaluation"/"evaluation"/"work"
data = read(work/"endpoint_records.json")
raw,pools = cohort("P115_C2_MLE")
indexed = {row["id"]:p for p in pools for row in p["rows"]}
match = matcher()
rows = []
for row in data:
    geometry = row["geometry"]
    old = raw[row["original"]]
    output = dict(id=row["id"], original=row["original"], arm=row["arm"],
                  composition_match=False, fingerprint=False, prior_pool_comparable=0,
                  prior_pool_match=False, matcher_unknown=False, detail=None)
    if geometry["valid"]:
        assert sha(geometry["cif"]) == geometry["cif_sha256"]
        assert sha(geometry["structure_json"]) == geometry["structure_sha256"]
        st = Structure.from_dict(read(geometry["structure_json"]))
        output["composition_match"] = same_comp(st, old["atom_symbols"])
        output["fingerprint"] = profile(st) is not None
        for prior in indexed[old["record_id"]]["rows"]:
            if not prior["valid"] or prior["id"]==old["record_id"]:
                continue
            if not same_comp(st, raw[prior["id"]]["atom_symbols"]):
                continue
            output["prior_pool_comparable"] += 1
            if not prior.get("cif") or not prior.get("cif_sha") or sha(prior["cif"]) != prior["cif_sha"]:
                raise ValueError("Missing or unverified historical peer CIF "+prior["id"])
            try:
                prior_structure = Structure.from_file(prior["cif"])
                equal, one_direction = pair(match, st, prior_structure)
                output["prior_pool_match"] |= bool(equal)
                output["matcher_unknown"] |= bool(one_direction)
            except (ValueError, RuntimeError, TypeError, IndexError, ArithmeticError) as exc:
                output["matcher_unknown"] = True
                output["detail"] = repr(exc)
    rows.append(output)
table(folder/"N18_E3_Fingerprint_Comparison.csv",rows)
