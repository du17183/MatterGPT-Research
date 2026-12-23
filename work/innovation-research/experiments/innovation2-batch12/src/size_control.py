# Same code as the step-zero check, 8-layer from-scratch reference only.
from pathlib import Path
here=Path(__file__).resolve().parent
s=(here/'probe.py').read_text().split('result={k:run(k)')[0]
assert s.count(' if old:')==1
s=s.replace(' if old:', ' if False:').replace("f'raw/probe-{seed}.csv'","f'raw/matched-init-{seed}.csv'")
exec(compile(s,str(here/'probe.py'),'exec'))
v=run(9301)
assert v['parameters']==read(B/'raw/gpu_diagnostic.json')['runs']['9301']['parameters']
(B/'raw/size_diagnostic.json').write_text(json.dumps(dict(gpu=torch.cuda.get_device_name(),elapsed=time.perf_counter()-start,optimizer_steps=0,run=v),indent=2))
