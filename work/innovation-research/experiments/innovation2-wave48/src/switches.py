CELLS={'fixed':'000','six':'000','plain':'110','jit':'110','auto':'111'}
def bits(n):return tuple(x=='1' for x in CELLS[n])
def loader(n):return 'ordinary' if n in ('plain','jit') else 'auto' if n=='auto' else 'prior'
