import csv,hashlib
from pathlib import Path
H=Path(__file__).resolve().parents[1]
P=H.parent.parent
D=P.parent
old=D/'slices_baseline_diagnostic_20261120'
ex=D/'experiments'
e=P/'experiments'
am=ex/'20261120_compute-1_pgcd_amfr_p0/amfr/profiling'
six=ex/'20261121_compute-1_sli2cry_p6'
def write(n,rr):
    with (H/n).open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['identity','source','bytes','sha256','scope_and_limit'])
        for tag,p,note in rr:
            ok=p and p.is_file()
            if ok:
                with p.open('rb') as g:
                    h=hashlib.sha256()
                    for chunk in iter(lambda: g.read(1024*1024), b""): h.update(chunk)
                    sha=h.hexdigest()
            else:sha=''
            w.writerow([tag,p if p else '未核查',p.stat().st_size if ok else '',sha,note+('；未找到文件' if p and not ok else '')])
write('P120_Dataset_Inventory.csv',[
('D20000',e/'P102_periodic_graph_identifiability_transformer/data/D20000.jsonl','20000 标签行；P81 原 CIF 绑定'),
('P81',e/'P81_supervised_data_scaling/manifests/P81_supervised_data_manifest.csv','4668 额外标签；MP20 权利和数据库全集单列'),
('P26 数据登记',e/'P26_dataset_reconstruction/reports/P26_data_provenance.csv','MP20 资产与出处'),
('P19 对齐',old/'p19_20261120/results/p19/orbit_dataset.jsonl.gz','2379 个可核对节点的真实标签'),
('V4 标签',old/'p20_20261120/results/p20/source_cifs.jsonl.gz','557 额外行，含与 P19 交集的来源表'),
('P116 独立目标',e/'P116_independent_target_generalization/reports/P116_Test_Set_Manifest.csv','160 结构；源图未与目标条件绑定'),
('AMFR 请求',am/'cohort.jsonl','500，保留失败'),
('AMFR Stage 1/2',am/'full_stage12.jsonl','500，498 进入 Stage 3'),
('AMFR 长短路径',am/'full_det_stage3.jsonl','500，策略与耗时配对'),
('P6 旧优化参数',six/'profiling/solver_inputs.jsonl.gz','48 组已序列化的原生目标记录'),
('本轮标签',H/'data/roster.csv','25225 行'),
('本轮节点标签',H/'data/aligned_v4.jsonl.gz','2379 行')])
p60=e/'P60_structure_aware_discrete_diffusion'
write('P120_Model_Inventory.csv',[
('E1/E3 确定性连续模型',None,'训练数据、结构、loss、checkpoint、划分、耗时及性能未核查'),
('原生 SLI2Cry',P/'repositories/SLICES-v4.0.2/src/slices/core.py','94ef8e079b69c37138159805e3c701b8df87a5d7'),
('P6 解析梯度',six/'src/geometry.py','无需重训'),
('AMFR',am.parent/'src/stage3.py','原始几何规则和回退，不依赖拟合权重'),
('P20 等价视图',e/'P20_multiview_contrastive_cpu/src/views.py','非连续几何回归'),
('P28 FUDGE',e/'P28_fudge_mbr/src/fudge28.py','历史前缀预测'),
('P60 条件离散',p60/'checkpoints/conditioned_00560.pt','序列模型，未加载'),
('P60 无标签离散',p60/'checkpoints/unlabelled_03200.pt','序列模型，未加载'),
('P10 图证书',ex/'20261121_compute-1_mattergpt_p10/src/voltage_graph.py','整数图工具')])
