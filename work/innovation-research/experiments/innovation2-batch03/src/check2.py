from core import *
if __name__=='__main__':
 assert loadmod('I11').unit('cpu')['exact']
 assert loadmod('I12').unit('cpu')['largest']<=50
 print('I11 and I12 PASS')
