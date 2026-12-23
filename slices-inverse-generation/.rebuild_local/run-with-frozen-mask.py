"""Dependably resolve the C2 mask recorded by the frozen component registry."""

import runpy
import sys
from pathlib import Path


def main():
    repo = Path(__file__).resolve().parents[1]
    mask_directory = repo / "archive/project/experiments/P30_constrained_curriculum/src"
    if not (mask_directory / "mask30.py").is_file():
        raise FileNotFoundError(mask_directory / "mask30.py")
    adapter = str(Path(sys.argv[1]).resolve(strict=True))
    sys.path.insert(0, str(mask_directory))
    sys.argv = [adapter, *sys.argv[2:]]
    runpy.run_path(adapter, run_name="__main__")


if __name__ == "__main__":
    main()
