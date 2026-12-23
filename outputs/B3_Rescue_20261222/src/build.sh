set -eu
for name in ordered probe;do
gcc -O3 -fPIC -shared -fno-fast-math -fno-builtin-pow -ffp-contract=off -mfma -mavx2 src/$name.c -o build/$name.so -lm
done
cp build/probe.so build/p.so
