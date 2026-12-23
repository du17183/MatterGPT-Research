from itertools import product

MODES={
 'narrow_top':(25,73,1,False),'wide_top':(25,112,1,False),'late_top':(49,124,1,False),
 'narrow_raw':(25,73,1,True),'wide_raw':(25,112,1,True),'late_raw':(49,124,1,True),
 'twice_top':(25,112,2,False),'twice_raw':(25,112,2,True),
 'middle_top':(37,100,1,False),'middle_raw':(37,100,1,True),
}
RATIOS=(.02,.05,.10,.20,.40)
POLICIES=tuple(product(MODES,RATIOS))
