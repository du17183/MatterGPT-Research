source "$(dirname "$0")/env.sh"
n=Thesis_03_B3_Chapter_Standalone
mkdir -p build/ch
for i in 1 2 3; do
 xelatex -no-shell-escape -halt-on-error -interaction=nonstopmode -output-directory=build/ch "$n.tex" >"logs/b3_tex$i.log" || { tail -18 "logs/b3_tex$i.log";exit 1; }
 if [ "$i" = 1 ]; then (cd build/ch; BIBINPUTS="$T:" bibtex "$n") >logs/bib.log; fi
done
cp "build/ch/$n.pdf" .; pdfinfo "$n.pdf"|grep Pages
grep -iE 'Warning|overfull|undefined|missing character' logs/b3_tex3.log || true
