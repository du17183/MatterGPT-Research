"""Disjoint physical switches for the sealed deployment."""
CELLS={'six':'000','d':'100','p':'010','c':'001','dp':'110','dc':'101','pc':'011','auto':'111'}
def bits(n):
 a=CELLS[n] if n in CELLS else {'fixed':'000','ordinary':'110'}[n]
 return tuple(x=='1' for x in a)
def loader(n):
 return 'ordinary' if n=='ordinary' else 'auto' if bits(n)[2] else 'prior'

