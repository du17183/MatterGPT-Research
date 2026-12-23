source "$(dirname "$0")/env.sh"
"$DPY" src/report.py
"$DPY" /home/research-user/.codex/plugins/cache/openai-primary-runtime/documents/26.1215.10148/skills/documents/render_docx.py Thesis_09_Supervisor_Report.docx --output_dir build/doc --emit_pdf --dpi 108 >logs/report_render.log 2>&1
cp build/doc/Thesis_09_Supervisor_Report.pdf .
"$PY" src/proof.py Thesis_09_Supervisor_Report.pdf doccheck 2 462
pdfinfo Thesis_09_Supervisor_Report.pdf |grep Pages
