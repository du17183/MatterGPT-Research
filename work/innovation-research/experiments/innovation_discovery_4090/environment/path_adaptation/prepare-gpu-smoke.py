"""Write a CUDA-only adaptation of the frozen functional smoke in a new directory."""

import argparse
from difflib import unified_diff
from pathlib import Path
from textwrap import indent


def replace_once(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f"unexpected frozen adapter source near {old!r}")
    return source.replace(old, new, 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    repo = Path(__file__).resolve().parents[1]
    source = next(repo.glob("archive/project/experiments/P443_P445_*/scripts/frozen_generation.py"))
    original = source.read_text()
    adapted = replace_once(original, "import sys\n", "import sys\nimport time\n")
    adapted = replace_once(adapted, "    assert os.environ.get('CUDA_VISIBLE_DEVICES')==''\n", "")
    adapted = replace_once(
        adapted,
        "    assert not torch.cuda.is_initialized()\n    tokenizer",
        "    assert torch.__version__ == '2.9.0+cu128' and torch.cuda.is_available()\n"
        "    device = torch.device('cuda:0')\n"
        "    torch.set_float32_matmul_precision('highest')\n"
        "    assert torch.equal((torch.ones(4, device=device) + 1).cpu(), torch.full((4,), 2.0))\n"
        "    print(torch.__version__, torch.version.cuda, torch.cuda.get_device_name(device), "
        "torch.cuda.is_bf16_supported(), flush=True)\n"
        "    tokenizer",
    )
    adapted = replace_once(adapted, "        model.eval()\n", "        model.eval().to(device)\n")
    old = "        spec=next(r for r in requests if r['training_seed']==seed)\n"
    preflight = (
        "        first = next(r for r in requests if r['training_seed'] == seed)\n"
        "        jobs = [r for r in requests if r['training_seed'] == seed "
        "and r['target_id'] == first['target_id'] and r['sampling_seed'] == first['sampling_seed']]\n"
        "        assert len(jobs) == 8\n"
        "        for spec in jobs if seed == 9301 else [first]:\n"
        "            torch.cuda.reset_peak_memory_stats(device)\n"
        "            torch.cuda.synchronize(device)\n"
        "            started = time.perf_counter()\n"
    )
    adapted = replace_once(adapted, old, preflight)
    start = adapted.index("        s=Prefix(g)")
    end = adapted.index("    assert not torch.cuda.is_initialized()")
    body = adapted[start:end]
    body = replace_once(body, "        del model, checkpoint, state\n", "")
    body = replace_once(body, "dtype=torch.float32)", "dtype=torch.float32,device=device)")
    body = replace_once(body, "torch.eye(len(systems))", "torch.eye(len(systems),device=device)")
    body = replace_once(body, "dtype=torch.long)", "dtype=torch.long,device=device)")
    body = replace_once(body, "dtype=torch.float64)", "dtype=torch.float64,device=device)")
    body = replace_once(body, "logits.numpy()", "logits.cpu().numpy()")
    body = replace_once(
        body, "        out.append(dict(seed=seed",
        "        torch.cuda.synchronize(device)\n"
        "        out.append(dict(device=str(device),request_id=spec['request_id'],"
        "sampling_seed=spec['sampling_seed'],draw=spec['draw_index'],target_id=spec['target_id'],"
        "condition=spec['condition'],wall_s=time.perf_counter()-started,"
        "peak_gpu_bytes=torch.cuda.max_memory_allocated(device),seed=seed",
    )
    adapted = adapted[:start] + indent(body, "    ") + "        del model, checkpoint, state\n" + adapted[end:]
    adapted = replace_once(adapted, "    assert not torch.cuda.is_initialized()\n", "    assert torch.cuda.is_initialized()\n")
    args.output.mkdir()
    (args.output / "frozen_generation_cuda.py").write_text(adapted)
    delta = unified_diff(original.splitlines(keepends=True), adapted.splitlines(keepends=True),
                         fromfile=str(source.relative_to(repo)), tofile="frozen_generation_cuda.py")
    (args.output / "cuda_adapter.diff").write_text("".join(delta))


if __name__ == "__main__":
    main()
