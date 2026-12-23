from core import *
import inspect,ast,types,textwrap
def lift(source):
 tree=ast.parse(textwrap.dedent(source));fn=tree.body[0]
 sites=[t for t in ast.walk(fn) if isinstance(t,ast.BinOp) and ast.unparse(t)=='index + 1']
 assert len(sites)==3
 class Rewrite(ast.NodeTransformer):
  def visit_BinOp(self,node):
   if node in sites:return ast.Name('_slot',ast.Load())
   return self.generic_visit(node)
 Rewrite().visit(fn)
 fn.body.insert(0,ast.parse('_slot=index+1').body[0])
 return ast.fix_missing_locations(tree)
def install(loop):
 f=loop.transformer;d=dict(f.__globals__)
 exec(compile(lift(inspect.getsource(f)),'<kv-ssa>','exec'),d)
 loop.transformer=types.MethodType(d['transformer'],loop)
def unit(dev):
 src="""def toy(index,k,v,n):
 mask=n<=index+1
 for j in range(4):
  k[j].index_fill_(0,index+1,2)
  v[j].index_fill_(0,index+1,3)
 return mask,k,v"""
 a={};b={};exec(src,a);exec(compile(lift(src),'<test>','exec'),b)
 for j in range(0,415):
  def run(f):return f['toy'](torch.tensor([j],device=dev),torch.zeros(4,416,device=dev),torch.zeros(4,416,device=dev),torch.arange(416,device=dev))
  assert all(torch.equal(p,q) for p,q in zip(run(a),run(b)))
 return dict(params=0,steps=0,positions=415)

