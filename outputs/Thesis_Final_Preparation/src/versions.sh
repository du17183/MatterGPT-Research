source "$(dirname "$0")/runtime.sh"
{ uname -a; lscpu|head -20; xelatex --version|head -2;soffice --version
for p in "$CP" "$GP" "$AP" "$PY" "$DPY"; do echo "$p"
"$p" -c 'import sys,importlib.metadata as m;print(sys.version.split()[0]);print(" ".join(sorted({i.name+"="+i.version for i in m.distributions() if i.name.lower() in "numpy scipy pandas matplotlib torch ase nequip pymatgen slices alignn dgl transformers python-docx".split()})))'
done; } > logs/environment.txt
