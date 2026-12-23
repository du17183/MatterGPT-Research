set -eu
source env.sh
for name in lift measure_lift;do
 opt=""
 if [ "$name" = measure_lift ];then opt="-DCOUNT";fi
 g++ -std=c++17 -O3 -mpopcnt -fPIC -shared -Wl,-Bsymbolic -Wall $opt src/lift.cpp -o build/$name.so
done

