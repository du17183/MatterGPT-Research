source "$(dirname "$0")/env.sh"
mkdir -p build/pdf
for part in "$@";do
 f=B3_08_$part
 render(){ xelatex -no-shell-escape -halt-on-error -interaction=nonstopmode -output-directory=build/pdf "$f.tex" > "logs/$f.stdout"; }
 render
 if [ "$part" = Chapter_Draft ];then
  (cd build/pdf; BIBINPUTS="$D:" bibtex "$f") > logs/bib.log
  render
 fi
 render
 cp "build/pdf/$f.pdf" .
 pdfinfo "$f.pdf"|grep Pages
 pdftotext -layout "$f.pdf" "build/pdf/$f.txt"
 pdftoppm -scale-to 620 -png "$f.pdf" "build/pdf/$part"
done
