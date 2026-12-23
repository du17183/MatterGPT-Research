"""Prepare a local one- or eight-request variant of the frozen CPU smoke adapter."""

import argparse
from difflib import unified_diff
from pathlib import Path
from textwrap import indent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--seed", type=int, choices=(9301, 9302, 9303), required=True)
    parser.add_argument("--candidates", type=int, choices=(1, 8), required=True)
    args = parser.parse_args()
    repo = Path(__file__).resolve().parents[1]
    source = next(repo.glob("archive/project/experiments/P443_P445_*/scripts/frozen_generation.py"))
    original = source.read_text()
    adapted = original.replace("import sys\n", "import sys\nimport time\n")
    adapted = adapted.replace("for spec in info['models']:", f"for spec in info['models']:\n"
                              f"        if spec['training_seed'] != {args.seed}:\n            continue")
    old = "        spec=next(r for r in requests if r['training_seed']==seed)\n"
    assert adapted.count(old) == 1
    adapted = adapted.replace(old, (
        "        first = next(r for r in requests if r['training_seed'] == seed)\n"
        "        jobs = [r for r in requests if r['training_seed'] == seed "
        "and r['target_id'] == first['target_id'] and r['sampling_seed'] == first['sampling_seed']]\n"
        "        assert len(jobs) == 8\n"
        f"        for spec in jobs[:{args.candidates}]:\n"
        "            started = time.perf_counter()\n"
    ))
    start = adapted.index("        s=Prefix(g)")
    end = adapted.index("    assert not torch.cuda.is_initialized()", start)
    body = adapted[start:end].replace(
        "        out.append(dict(seed=seed",
        "        out.append(dict(device='cpu',request_id=spec['request_id'],"
        "sampling_seed=spec['sampling_seed'],draw=spec['draw_index'],target_id=spec['target_id'],"
        "condition=spec['condition'],wall_s=time.perf_counter()-started,seed=seed",
    )
    body = body.replace("        del model, checkpoint, state\n", "")
    adapted = adapted[:start] + indent(body, "    ") + "        del model, checkpoint, state\n" + adapted[end:]
    args.output.mkdir()
    (args.output / "frozen_cpu_requests.py").write_text(adapted)
    difference = unified_diff(original.splitlines(keepends=True), adapted.splitlines(keepends=True),
                              fromfile=str(source.relative_to(repo)), tofile="frozen_cpu_requests.py")
    (args.output / "adapter.diff").write_text("".join(difference))


if __name__ == "__main__":
    main()
