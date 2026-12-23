from core import *
if __name__=='__main__':
 assert loadmod('I11').unit('cpu')['shared']
 assert loadmod('I12').unit('cpu')['exact']
 print('I11 and I12 PASS')
