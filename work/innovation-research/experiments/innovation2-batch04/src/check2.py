from core import *
if __name__=='__main__':
 assert loadmod('I11').unit('cpu')['enable']
 assert loadmod('I12').unit('cpu')['equal']==417
 print('I11 and I12 PASS')
