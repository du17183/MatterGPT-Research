# B 面板第二套种子的长尾

从启动至各里程碑的墙钟秒。B3 单槽和 relax 事件的用时分别列出，两者存在包含关系。

|方法|生成结束|B3 最后结束|最后 D4|最慢 B3 槽|单槽秒|该槽 relax 秒|状态|
|---|---|---|---|---|---|---|---|
|fixed|4.084|9.846|11.076|[JVASP-116744-0](raw/live-dev-b-1-fixed/pool_003/draw-000/receipt.json)|4.289|1.690|UNIQUE_CIF|
|six|4.575|9.506|9.937|[JVASP-57374-0](raw/live-dev-b-1-six/pool_000/draw-000/receipt.json)|2.326|0.404|UNIQUE_CIF|
|mle|4.699|9.703|9.977|[JVASP-57374-1](raw/live-dev-b-1-mle/pool_000/draw-001/receipt.json)|2.516|0.656|UNIQUE_CIF|
|rawsix|4.602|12.161|12.396|[JVASP-29551-1](raw/live-dev-b-1-rawsix/pool_006/draw-001/receipt.json)|3.809|0.978|UNIQUE_CIF|
|S2|4.581|9.554|9.871|[JVASP-57374-0](raw/live-dev-b-1-S2/pool_000/draw-000/receipt.json)|2.320|0.393|UNIQUE_CIF|
|I06|4.686|9.224|9.921|[JVASP-57374-0](raw/live-dev-b-1-I06/pool_000/draw-000/receipt.json)|2.355|0.397|UNIQUE_CIF|
|I09|4.713|9.673|9.936|[JVASP-57374-0](raw/live-dev-b-1-I09/pool_000/draw-000/receipt.json)|2.382|0.398|UNIQUE_CIF|
|I11|4.745|9.436|9.812|[JVASP-57374-2](raw/live-dev-b-1-I11/pool_000/draw-002/receipt.json)|2.356|0.767|UNIQUE_CIF|
|I20|5.078|25.652|25.671|[JVASP-29551-0](raw/live-dev-b-1-I20/pool_006/draw-000/receipt.json)|18.226|17.332|GEOMETRY_REJECTED|

I20 相对同底座晚 0.503 秒生成完，末个 B3 晚 16.145 秒，整个面板晚 15.734 秒。JVASP-29551-0 最后完成，单槽 18.226 秒，relax 事件约占该槽的 95.10%，结果为几何拒收。现有证据定位到松弛阶段，不能推断所有使用该模块的样本都慢，也不能据此分解松弛器内部原因。全程计入该次运行，不删除、不补做。另三组交付分别是 21、19、20，对照为 21、21、19。其余组也无持续增量。
