# 论文第二修订版

**原件恢复 READY。** GitHub 私有 Release 为 `thesis-r2-20261210`。4 个交付文件通过 Release SHA256。完整包解开 182 个文件，其中 181 项通过内部 SHA256。

| 检查项 | 结果 |
| --- | --- |
| 原 PDF | 81 页 A4，81 页均可解析内容流。抽查封面、正文、表格和末页的原 PDF 渲染。 |
| Word | LibreOffice 26.8 渲染为 58 页。OOXML 含 395 段、22 表、340 个原生公式和 6 张内嵌图。抽查了标题、公式、图表和末页。 |
| 可编译源文件 | 独立源包 67 个文件，覆盖六章、`ustbthesis.cls`、`references.bib`、参考文献块、图表和工具脚本。 |
| 参考文献 | `references.bib` 有 32 条。冻结构建入口使用随包提供的参考文献块。 |
| 研究证据 | 完整包提供 `Thesis_Claim_Evidence_Matrix.csv`、`R2_Change_Log.md` 和学校模板来源记录。 |
| LaTeX 本机编译 | READY。隔离 TeX Live 2026 使用原 `tools/build_pdf.sh` 编译三遍，重建 81 页 A4 PDF。最终编译日志通过缺字、未定义引用和未定义引文检查。 |

原件位于项目 `recovery_assets/thesis/`，交付目录是 `recovery_assets/extracted/thesis-complete/thesis_final_revision2/`。源码及文档中的个人字段以原交付为准。

重编译件与原发布件各自记录独立 SHA256。随包审计脚本核验了三张流程图、32 个参考链接、24 个 DOI 和 Word 参数表。

[Release 校验](evidence/private-thesis-sha256.log) · [成员校验](evidence/thesis-member-sha256.log) · [重编译审计](evidence/thesis-recompiled-labels.json)
