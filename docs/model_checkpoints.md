# 权重恢复

三份主生成权重分别为 seed 9301、9302、9303，step 2000，每份 216,661,707 B。以[冻结清单](../slices-inverse-generation/manifests/CHECKPOINT_INDEX.csv)的 SHA256 为准。下载中断目录 run-fetch 有同名残片，不能按文件名直接选取。已验证的完整文件在 slices-inverse-generation/local_runs/run-fetch-resumed/assets/weights。其他试验权重、可疑二进制、缓存及 pickle 混合列入[候选清单](../checkpoints/MODEL_MANIFEST.csv)，后缀命中数量不代表可加载模型数。

~~~bash
mkdir -p local-assets/weights
gh release download p115-mle-weights-v1 --repo du17183/slices-inverse-generation --dir local-assets/weights --pattern '*.pt'
python3 - <<'PY'
import csv,hashlib,pathlib
for r in csv.DictReader(open('slices-inverse-generation/manifests/CHECKPOINT_INDEX.csv')):
    p=pathlib.Path('local-assets/weights')/r['download_url'].split('/')[-1]
    assert p.stat().st_size==int(r['bytes'])
    assert hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256']
    print(r['training_seed'],'OK')
PY
~~~

保持不同词表、属性顺序及模型配置的对应关系。W41、Batch14、ALIGNN、NequIP 和其他代理需从离线快照恢复。不得直接加载来源不可信的 pickle 或任意模型对象。
