from common import *
from zipfile import ZipFile
def jar():
 z=E/'innovation2-q01-oracle/data/jarvis-dft-3d-2021.zip'
 with ZipFile(z) as f,f.open('jdft_3d-8-18-2021.json') as s:return json.load(s),sha(z.read_bytes())
if __name__=='__main__':
 old=get(E/'innovation2-batch15/data/excluded.json')
 ids=set(old['jid']);form=set(tuple(map(tuple,x)) for x in old['formula'])
 for r in read(E/'innovation2-batch15/data/panel.csv'):
  ids.add(r['target']);form.add(ast.literal_eval(r['formula']))
 for r in get(E/'innovation2-batch16/raw/P116/targets.json'):
  form.add(tuple(reduced(r['atom_symbols']).items()))
 base=[x for x in read(E/'innovation2-batch14/data/clean.csv') if x['split']!='unused']
 sy={tuple(dict(ast.literal_eval(x['formula']))) for x in base}
 ref=[dict(id=a['id'],formula=a['formula']) for a in get(D/'reference_identity.json')]
 elements={s for a in ref for s in a['formula']}
 records,h=jar()
 for r in records:
  if r['jid'] in ids:form.add(tuple(reduced(r['atoms']['elements']).items()))
 z=[];registered=set()
 for row in sorted(records,key=lambda x:sha(('G17B.v1/'+x['jid']).encode())):
  # Discard all attributes except reduced counts and archive identity
  f=reduced(row['atoms']['elements']);k=tuple(f)
  if row['jid'] in ids or tuple(f.items()) in form or k in sy or k in registered:continue
  if 2<=len(f)<=5 and sum(f.values())<=20 and set(f)<=elements:
   registered.add(k);z.append(dict(id=row['jid'],formula=f))
 assert len(z)>=512
 save(D/'external_queries.json',z[:512])
 save(D/'catalog.json',ref)
 save(D/'external_exclusion.json',dict(jar_sha=h,excluded_ids=len(ids),excluded_formula=len(form),excluded_systems=len(sy),eligible=len(z),selected=512,shared_systems=len(sy&{tuple(t['formula']) for t in z[:512]})))
 print(get(D/'external_exclusion.json'))
 print(Counter(len(a['formula']) for a in z[:512]))
