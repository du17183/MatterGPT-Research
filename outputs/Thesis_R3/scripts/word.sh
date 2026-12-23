set -eu
source scripts/env.sh
mkdir -p tmp/lo
"$DPY" scripts/word.py >logs/word.log 2>&1 || { tail logs/word.log; exit 1; }
cat logs/word.log
soffice -env:UserInstallation=file://$O/tmp/lo --headless --convert-to pdf --outdir tmp thesis_revision3.docx
pdftotext -layout tmp/thesis_revision3.pdf logs/word.txt
"$DPY" scripts/pages.py tmp/thesis_revision3.pdf word
