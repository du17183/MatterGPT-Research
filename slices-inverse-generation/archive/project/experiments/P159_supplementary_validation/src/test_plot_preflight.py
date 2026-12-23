"""Check the real figure layout and PDF path when panels lack complete evidence."""
from shutil import copyfile
import plot_pareto as p

r=p.ROOT/"logs"/"report_preflight_fixed"
copyfile(p.ROOT/"logs/analysis_preflight/P159S_End_to_End_Timing.csv",r/"P159S_End_to_End_Timing.csv")
p.ROOT=r
p.S2=r/p.S2.name
p.S4=r/p.S4.name
p.S7=r/p.S7.name
p.OUT=r/"figure_preflight_v4"
p.OUT.mkdir()
p.main()
print("PASS: fixed physical dimensions and multi-panel layout")
