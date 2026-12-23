"""Dispatch the sealed P96 CPU workers with the same 16-worker recovery contract as P184."""
from data189 import ROOT
import reconstruct_resume184 as template
from sample189 import EARLY

def run():
    template.P=ROOT/"P189_independent_validation"
    template.H=template.P/"p96_shared_recovery"
    template.ARMS=EARLY
    template.run()
if __name__=="__main__":
    run()
