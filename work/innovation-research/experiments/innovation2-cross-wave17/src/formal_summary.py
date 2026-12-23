"""Report six-group throughput and the count/time shortfalls without pooling away failures."""
from decimal import Decimal,ROUND_FLOOR
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/'raw'


def load(p):
    return json.loads(p.read_bytes())


def stats(arm):
    return f"{arm['unique']}／{arm['seconds']:.3f}／{arm['rate']:.2f}"


def main():
    receipts={a:load(RAW/f'audit-formal-{a}.json') for a in ('fused','blend')}
    assert all(len(x['blocks'])==6 for x in receipts.values())
    primary,calibrated=[receipts[name] for name in ('fused','blend')]
    lines=['# 正式六组　原子声明置换的完整吞吐','',
           '48 个预先封存的新约分组成，六组各 8 个。固定共享真实设定为三候选及三 B3 槽，原六基线与两个试验各为六候选及三 B3 槽。表格中的三项依次是合理唯一 CIF 数、冷启动至最后 D4 完整秒数及每分钟合理唯一 CIF。仅以固定共享快版作为正式判定分母。','',
           '| 组 | 固定共享 | 原六候选 | 未校准置换 | 相对固定 | 首动作校准 | 相对固定 |',
           '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
    margins={}
    for group,record in primary['blocks'].items():
        other=calibrated['blocks'][group]
        for name in ('fixed','six'):
            assert record['arms'][name]==other['arms'][name]
        fixed,base,fast=(record['arms'][n] for n in ('fixed','six','fused'))
        corrected=other['arms']['blend']
        f,t=(r['fixed_thr_gain_pct'] for r in (record,other))
        lines.append(f"| {group[-1].upper()} | {stats(fixed)} | {stats(base)} | {stats(fast)} | {f:+.2f}% | {stats(corrected)} | {t:+.2f}% |")
        margins[group]={}
        for name,row in [('fused',fast),('blend',corrected)]:
            tick=Decimal(str(row['seconds']))
            timebase=Decimal(str(fixed['seconds']))
            factor=Decimal('1.10')*fixed['unique']
            need=int((factor*tick/timebase).to_integral_value(rounding=ROUND_FLOOR))+1
            allow=Decimal(row['unique'])*timebase/factor
            maxima=24*timebase/factor
            margins[group][name]=dict(required_upper_strict_count=need,observed_count=row['unique'],
                                      max_seconds_with_observed_count=float(allow),
                                      full_slot_max_seconds=float(maxima),seconds_gap=float(tick-allow))
    lines+=['','在既有耗时下，交付所需的最少整数取严格大于目标吞吐所对应的数量。24 槽的计时阈值只刻画数量饱和的理想假设。 [逐组缺口与精确分式统计](../raw/formal-margins.json)','']
    for name,label in (('fused','未校准置换'),('blend','首动作校准')):
        rec=receipts[name]
        count=sum(r['strict_fixed_threshold'] for r in rec['blocks'].values())
        a,b=rec['pooled'][name],rec['pooled']['six']
        if rec['gate']['pass_formal']:
            status='GO'
        else:
            status='STOP'
        lines.append(f'- {label} **{status}**，{count}/6 组严格超过固定共享 10%。六组合计合理总数 {b["valid"]} → {a["valid"]}，联合属性命中唯一数 {b["joint"]} → {a["joint"]}。')
    lines+=['','[未校准版原始审计](../raw/audit-formal-fused.json) · [首动作校准版原始审计](../raw/audit-formal-blend.json)']
    (ROOT/'reports/Formal_Results.md').write_text('\n'.join(lines)+'\n')
    (RAW/'formal-margins.json').write_text(json.dumps(margins,indent=2)+'\n')


if __name__=='__main__':
    main()
