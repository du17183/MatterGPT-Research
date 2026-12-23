"""Unpooled P338 regression on the historical watchdog interruption."""
from concurrent.futures import ThreadPoolExecutor
import json
from replay import ROOT,STAGE,Lane,ALL

def main():
    p96=ROOT.parent/"P96_component_aware_backend_repair"
    report=json.loads((p96/"manifests/panel_watchdog_interruption.json").read_text())
    history=json.loads((ROOT.parent/"P95_reconstruction_property_bottleneck_attribution/manifests/history_rows.json").read_text())
    case=next(r for r in history if r["id"]==report["case_id"])
    r=dict(case_id="archived_watchdog",raw=case["raw"],seed=int(case["reconstruction_rng_seed"]),
           index=int(case["index"]),request=case["id"],archived_report=report,stratum="archive_only")
    p=ROOT/"manifests/archived_watchdog.json"
    with p.open("x") as f:json.dump(r,f,indent=2)
    def work(entry):
        i,arm=entry
        with Lane(STAGE/"timeout_workers"/arm) as lane:
            lane.request(r,arm,"cold",i)
    with ThreadPoolExecutor(max_workers=5) as pool:
        list(pool.map(work,enumerate(ALL)))

if __name__=="__main__":main()
