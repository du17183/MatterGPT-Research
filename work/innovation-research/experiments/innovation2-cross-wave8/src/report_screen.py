"""Report the fifty combinations of scored novelty and guarded original class."""
from views import ROOT, GUARDS, SIGNATURES
import json

report=json.loads((ROOT/'raw/screen.json').read_bytes())
labels=dict(ordered='有序边词元',indexed_edges='固定站点边多重集',periodic='规范周期图',
            type_voltage='元素对与位移维数',quotient_wl='颜色商图 WL',components_rank='分量、秩、覆盖',
            recent_edges='最近三条完整边',degree_profile='元素与点度',endpoint_order='有序边端',
            class_counts='元素对计数')
out=['# 第八轮50项　双视图前缀匹配','',
     '对固定随机带的两个视图取得早期前缀，用十种新类评分与五种原类守护组合筛选。枚举后三槽最多八种分配，用新类严格增加并保留守护原类作为并列条件。历史混合槽仍无真实端点，因此表内前缀机会与真实 D4 交付分开。','',
     '| 编号 | 评分信号 | 必保留的原类 | 涉及旧组成 | 切换槽 | 新增前缀类 | B组第5槽保留 |',
     '| --- | --- | --- | ---: | ---: | ---: | --- |']
i=0
for metric in SIGNATURES:
    for guard in GUARDS:
        i+=1
        r=report['stats'][f'{metric}|{guard}']
        out.append(f"| V{i:02d} | {labels[metric]} | {labels[guard]} | {r['switch']} | {r['changed_lanes']} | {r['early_classes_added']} | {'是' if r['b_kept'] else '否'} |")
assert i==50
out.extend(['','选择颜色商图 WL 的新类评分，守护轴平移规范周期图类。动机是第七轮只知道原路可能重复，双视图同时检查替换是否提供新增类。选中后只恢复原或置换前缀的同槽状态，各槽仍只形成一次最终原生提议。 [CPU筛查](../raw/screen.json) · [SpecInfer](https://arxiv.org/abs/2305.09781) · [SGLang](https://arxiv.org/abs/2312.07104)',''])
(ROOT/'reports/Search_50.md').write_text('\n'.join(out))
