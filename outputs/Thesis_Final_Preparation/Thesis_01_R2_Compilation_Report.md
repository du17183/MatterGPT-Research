# 01　R2 构建与版面复核

原始 Word、PDF、LaTeX ZIP 和完整包均通过发行 SHA256，完整 ZIP 解压测试通过。运行 bash src/hist.sh 将 LaTeX 包解到 build/r2，仅对副本执行 tools/build_pdf.sh。USTB 模板由 manuscript/main.tex 加载 ustbthesis.cls。XeTeX 0.999998、TeX Live 2026，三轮构建。未替换正文或字体。

|核查|结果|
|---|---|
|页数|原件与重编均 81 页。17 张完全空白的物理页在两版位置相同，见逐页表。需按双面起章要求核对，不能擅删|
|全文|43 个源资产、994 个非空 TeX 行已索引。两份 PDF 均逐页提取文字，逐页灰度渲染至长边 1030 像素。80 页文字及像素相同，第 77 页签字日期间距变化，去除空白后正文一致|
|交叉引用|6 个图目录项、16 个表目录项。12 个 equation 环境，11 个显式 eq 标签，另有未标标签的编号式。无重复标签、未定义引用或已识别的编号冲突。伪代码按源段落及正文核查，不按浮动体数量推断完整性|
|文献|references.bib、实际输入 references.tex、引用键集合各32，差集为空。无遗失项。格式、DOI 与现行校规仍需送审前核对|
|字体与图片|无缺图、缺字或缺字体报错。末轮有 xeCJK 字族重定义及 xcolor 旧选项警告|
|版面|末轮 3 个 Underfull hbox，无 Overfull 报告。缩略复核未发现明显表格溢出版心。行距、分表标题和签名页仍需纸样校对。可编译不代表格式审核通过|

证据见 [校验](logs/r2hash.log)、[末轮日志](logs/tex/XeLaTeX_pass3.log)、[逐页记录](results/R2_pdf_pages.csv)、[缩略图](results/R2_contact.png)、[标签](results/R2_labels.csv)、[逐行索引](results/R2_line_index.csv)。
