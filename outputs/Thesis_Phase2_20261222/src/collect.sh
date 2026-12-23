source "$(dirname "$0")/env.sh"
for f in W46_raw W47_raw fixed_raw budget; do cp "$T/raw/$f.csv" raw/;done
cp "$B/results/new_raw.csv" raw/
cp "$A"/P348*/P351*/P351_{Geometry_Comparison,Solver_Comparison,Paired_Effects}.csv raw/
cp "$E"/N14_deep_4090/confirmation/{Raw_P96_Arms,Paired_Requests,Proxy_Paired_Deltas}.csv raw/

cp "$T/results/summary.csv" raw/P116_summary.csv
cp "$T/results/P406/"* raw/
cp "$T/results/old_endpoints.csv" raw/
cp "$B/results/historical_exact_summary.csv" raw/
cp "$T/Thesis_02_C2_Ablation.csv" raw/
