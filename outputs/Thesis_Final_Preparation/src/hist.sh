source "$(dirname "$0")/env.sh"
(cd "$R/outputs/thesis-r2";sha256sum -c RELEASE_SHA256SUMS;unzip -tq *complete.zip)>logs/r2hash.log
[ -f build/r2/tools/build_pdf.sh ] || unzip -q "$R/outputs/thesis-r2/thesis_revision2_latex.zip" -d build/r2
bash build/r2/tools/build_pdf.sh
cp -r build/r2/validation logs/tex
for b in "$R"/outputs/thesis-r2/*.pdf build/r2/pdf/*.pdf "$S"/B3_08*.pdf;do
 a=$(basename $(dirname "$b"))-$(basename "$b" .pdf)
 pdfinfo "$b" >logs/$a.pdfinfo
 pdftotext -layout "$b" build/$a.txt
done
(cd "$S";sha256sum -c --quiet B3_SHA256SUMS;sha256sum -c --quiet config/before.sha256)
mkdir -p build/b3;cp -a "$S"/{src,results,raw,B3_04_Paired_Statistics.csv,B3_05_Budget_Boundary_Tests.csv} build/b3
bash build/b3/src/offline.sh > logs/b3_offline.log
cat logs/b3_offline.log
