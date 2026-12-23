"""Group physical proposal-seeded draws into the previously locked logical pool."""
from pathlib import Path
import metrics111
from paths206 import D
from data189 import seed

tag="p208_guidance"
source=D/tag/"evaluation/work/endpoint_records.json"
original_read=metrics111.read
def read(path):
    data=original_read(path)
    if Path(path)==source:
        for q in data:
            # P111's pool key includes sampling_seed. Keep physical identity
            # in original endpoint records and expose a single logical pool seed.
            q["physical_proposal_seed"]=q["sampling_seed"]
            q["sampling_seed"]=seed("p208 logical pool",q["comp_group"])
    return data

metrics111.D=D
metrics111.read=read
metrics111.prepare(tag)
