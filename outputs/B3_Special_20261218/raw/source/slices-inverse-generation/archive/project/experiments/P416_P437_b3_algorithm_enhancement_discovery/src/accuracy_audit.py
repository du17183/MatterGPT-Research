"""Reanalyze the saved per-index indicators without new objective calls."""
from collections import defaultdict
from pathlib import Path
import csv
import numpy as np

from registry import ROOT,write_csv


def main():
    phase=ROOT/'P423_B07_gradient_error_certificate'
    rows=[]
    for f in sorted((phase/'raw').glob('*_A2.npz')):
        base=f.name.removesuffix('_A2.npz')
        with np.load(f,allow_pickle=False) as alt,np.load(ROOT/'manifests/objective_states'/f'{base}.npz',allow_pickle=False) as src:
            truth=src['analytic'];original=src['b3_grad'];candidate=alt['gradient']
            selected=alt['refined']; stable=src['stable']; status=alt['tested_stable']; estimate=alt['indicator']
            studied=stable[selected]&status
            for i in range(len(truth)):
                rows.append(dict(state=base,coordinate=i,reference_stable=bool(stable[i]),
                    sampled=bool(np.isfinite(estimate[i])),estimated_error=float(estimate[i]) if np.isfinite(estimate[i]) else None,
                    baseline_error=float(abs(original[i]-truth[i])),modified_error=float(abs(candidate[i]-truth[i])),
                    branch_safe=bool(i in selected[studied]),empirically_covers=(bool(estimate[i]>=abs(original[i]-truth[i])) if i in selected[studied] else None)))
    write_csv(phase/'P423_B07_Empirical_Indicator_Coverage.csv',rows)
    count=[r for r in rows if r['branch_safe']]
    total=sum(r['empirically_covers'] for r in count)
    missing=sum(not r['sampled'] for r in rows)
    msg=(f'# 预设误差指标的离线校验\n\n在已有状态中，{total}/{len(count)} 个被抽查且支路稳定的坐标上，估计量覆盖了相对分支内解析参照的实际 B3 误差。'
         f'另有 {missing}/{len(rows)} 个坐标没有估计值。该样本内覆盖率只作机制说明，不代表普遍上界。全部数值来自已存梯度和指标，新增物理目标调用 0。\n')
    (phase/'P423_B07_Indicator_Calibration.md').write_text(msg)
    print('B07 coverage',total,'/',len(count),'unmeasured',missing,'/',len(rows))


if __name__=='__main__':main()
