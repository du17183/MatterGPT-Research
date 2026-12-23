set -eu
mkdir -p tmp results logs build/fig
: "${DPY:=python3}"
source scripts/fonts.sh
if [[ "${R5_RASTER_READY:-0}" != 1 ]];then
for x in figures/*.pdf;do p=build/fig/$(basename "$x" .pdf);pdftoppm -scale-to 2100 -singlefile -png "$x" "$p";done
fi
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

