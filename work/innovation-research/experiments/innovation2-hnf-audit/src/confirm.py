"""Sensitivity only, complete external scale sweep also using literal oldD.
Single-core serial panel order. Writes under a separate results folder."""
from bench import *
import bench as ben
def main():
 for n in ['start','collected','protocol','confirm']:check(C/(n+'.sha256'))
 verify();pin()
 out=R/'serial';out.mkdir(exist_ok=True)
 ben.smallarm=lambda stage:['SCL','TCL','DCL','oldD'] if stage=='ext' else ['SCL','TCL','DCL']
 ben.R=out
 for stage in ['b15','ext']:
  (out/(stage+'_truth.csv')).write_bytes((R/(stage+'_truth.csv')).read_bytes())
  bench(stage)
if __name__=='__main__':main()
