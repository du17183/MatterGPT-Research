"""Summarize completed independent rounds without conflating their development cohorts."""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
EXPS=ROOT.parent
ROUNDS={
    7:('商图门控','pool','Trigger_Decision.md','audit-dev-verified.json'),
    8:('双视图前缀','two-view','Decision.md','audit-dev.json'),
    9:('首词元支持比例','prefill','Decision.md','audit-dev.json'),
    10:('同批预填的首边覆盖','coverage','Decision.md','audit-dev.json'),
    11:('第 5 槽保护与置换入槽','reserve','Decision.md','audit-dev.json'),
    12:('同一物理起点的声明置换','anchored','Decision.md','audit-dev.json'),
    13:('更严格的首边碰撞门控','targeted','Decision.md','audit-dev.json'),
    14:('声明顺序的条件似然','prompt-fit','Decision.md','audit-dev.json'),
    15:('似然置换与等价启动','fused','Decision.md','audit-dev.json'),
    17:('跨视图首动作校准','blend','Decision.md','audit-dev.json'),
    19:('整段提示预填','parallel','Decision.md','audit-dev.json'),
}


def main():
    text=['# 原子声明置换复验总表','','## 旧 B 组的具体损失','',
          'JVASP-79050 的原第 5 条候选使三份交付彼此不同。原后三槽无条件置换后，第 5 条改为两个连通分量且绕行秩为 2，没有进入 B3；最终替入的第 4 条与原第 1 条为同一三维结构。原第 5 条与第 2 条直到第 25 个自由词元才分叉。保持物理起始原子不变后，该组成其余原子均同元素，自动保留原六候选。 [完整的 B 组收据](../../innovation2-cross-wave7/reports/Trigger_Decision.md)','','## 新组成的 RTX 4090 对照','',
          '每轮分别封存 24 个开发组成、三个随机种子。各报告保留本轮固定共享快版的真实三候选／三 B3 槽数据。原六对照和置换试验均六候选／三 B3 槽。表中吞吐是冷启动至最后一次 D4，按总交付除以总耗时，与当轮原六对照比较。','','| 轮次 | 方法 | 合理唯一 CIF | 交付变化 | 吞吐变化 | 合理／联合护栏 | 开发结论 |','| --- | --- | ---: | ---: | ---: | --- | --- |']
    formal_runs=0
    total=0
    for i,(name,arm,doc,filename) in ROUNDS.items():
        directory=EXPS/f'innovation2-cross-wave{i}'
        report=directory/'reports'/doc
        location=directory/'raw'/filename
        if not location.exists() or not report.exists():
            continue
        data=json.loads(location.read_bytes())
        if not data['gate']:
            continue
        total+=len(data['blocks'])*len(data['pooled'])
        g=data['gate'][arm] if i==7 else data['gate']
        old,new=[data['pooled'][a] for a in ('six',arm)]
        q=100*(new['unique']/old['unique']-1)
        t=100*(new['rate']/old['rate']-1)
        dev='GO' if g['pass_development'] else 'STOP'
        guard='通过' if new['valid']>=old['valid'] and new['joint']>=old['joint'] else '未通过'
        link=f'[第{i}轮证据](../../innovation2-cross-wave{i}/reports/{doc})'
        text.append(f"| {i} | {name} · {link} | {old['unique']} → {new['unique']} | {q:+.2f}% | {t:+.2f}% | {guard} | {dev} |")
        measured=set()
        for formal in (directory/'raw').glob('audit-formal*.json'):
            measured.update(json.loads(formal.read_bytes())['blocks'])
        formal_runs+=len(measured)
    text+=['',f'表内已归档 {total} 次预算合规的开发冷启动至 D4 运行，第七轮修正前的先导未计。完成的正式组总计 {formal_runs}。正式验收要求相对于固定共享快版六组逐组严格超过 10%。',
           '','[第十七轮正式六组](../../innovation2-cross-wave17/reports/Formal_Results.md) · [第十六轮胞元代表检查](../../innovation2-cross-wave16/reports/Decision.md) · [第十八轮位移校准上界](../../innovation2-cross-wave18/reports/Decision.md) · [第二十轮首边联合解码上界](../../innovation2-cross-wave20/reports/Decision.md)',
           '','C2、B3、E3、D4、原 checkpoint 和 R2 保持冻结。没有训练，R3 暂缓。各轮目录保存封存组成、规则、原始统计、运行脚本和 SHA256 校验。']
    (ROOT/'reports/Overview.md').write_text('\n'.join(text)+'\n')


if __name__=='__main__':
    main()
