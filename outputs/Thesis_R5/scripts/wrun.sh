set -eu
mkdir -p tmp results logs build/fig
: "${DPY:=python3}"
for x in figures/*.pdf;do p=build/fig/$(basename "$x" .pdf);if [[ "$x" -nt "$p.png" ]];then pdftoppm -scale-to 1800 -singlefile -png "$x" "$p";fi;done
variant=${1:-full}
tag=wd
stem=thesis_revision5
if [[ "$variant" = blind ]];then tag=wb; stem=${stem}_blind; fi
"$DPY" scripts/word.py "$variant" fields
soffice -env:UserInstallation=file://"$PWD"/tmp/profile$tag --headless --convert-to 'pdf:writer_pdf_Export:{"IsSkipEmptyPages":{"type":"boolean","value":"false"}}' --outdir tmp "$stem.docx"
"$DPY" scripts/pages_word.py "$stem"
"$DPY" scripts/word.py "$variant"
soffice -env:UserInstallation=file://"$PWD"/tmp/profile$tag --headless --convert-to 'pdf:writer_pdf_Export:{"IsSkipEmptyPages":{"type":"boolean","value":"false"}}' --outdir tmp "$stem.docx"
"$DPY" scripts/pages.py "tmp/$stem.pdf" "$tag"

