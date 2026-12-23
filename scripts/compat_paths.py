"""Optional compatibility links. Never overwrite an existing directory or link."""
import os
from pathlib import Path
base=Path(__file__).resolve().parents[1]
for d,src in [('work/innovation-research/archive','slices-inverse-generation/archive'),('slices-inverse-generation/archive/experiments','slices-inverse-generation/archive/early')]:
 p=base/d;q=base/src
 if p.is_symlink()or p.exists():print('kept',d);continue
 assert q.is_dir()
 p.symlink_to(os.path.relpath(q,p.parent),target_is_directory=True)
 print('linked',d,src)
