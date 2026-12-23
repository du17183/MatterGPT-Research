"""Two independent factors. Same D4 dispatch for every arm."""
CELLS={'S0':(0,0),'S1':(1,0),'S2':(0,1),'S3':(1,1)}
def bits(n):return True,True,bool(CELLS[n][1])
def loader(n):return 'auto' if CELLS[n][1] else 'ordinary'
def engine(n):return 'freeze' if CELLS[n][0] else 'optimize_for_inference'
