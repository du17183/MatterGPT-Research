import re,json,pathlib,subprocess,concurrent.futures
P=pathlib.Path
d=P('bibliography')
refs={}
for e in (d/'r2.bib').read_text().split('@')[1:]:
 k=e.split('{')[1].split(',')[0]
 r=dict(re.findall(r'  (\w+) = \{(.*?)\},?\n',e))
 if k=='archive': continue
 refs[k]='https://api.crossref.org/works/'+r['doi'] if 'doi' in r and k!='mattergpt' else r['url']
for k,v in [('gerber','10.32614/RJ-2019-030'),('collange','10.1016/j.parco.2015.09.001'),('curtis','10.1093/imamat/13.1.117'),('crystalformer','10.1016/j.scib.2025.09.035'),('wyckoff','10.1038/s41524-025-01940-8'),('crystalflow','10.1038/s41467-025-64364-4'),('maxsum','10.1145/2213556.2213580'),('farthest','10.1016/0304-3975(85)90224-5')]:
 refs[k]='https://api.crossref.org/works/'+v
refs.update(flowmm='https://proceedings.mlr.press/v235/miller24a.html',scipymap='https://docs.scipy.org/doc/scipy-1.16.2/tutorial/optimize.html',scipyfn='https://docs.scipy.org/doc/scipy-1.16.2/reference/optimize.minimize-lbfgsb.html',scipysrc='https://raw.githubusercontent.com/scipy/scipy/v1.16.3/scipy/optimize/_numdiff.py',slicessrc='https://github.com/xiaohang007/SLICES')
(d/'sources.json').write_text(json.dumps(refs,indent=1))
def go(kv):
 k,url=kv
 assert url.startswith('https://')
 p=d/(k+('.json' if 'api.crossref' in url else '.html'))
 if p.exists() and p.stat().st_size>100:return
 r=subprocess.run(['curl','--proto','=https','--proto-redir','=https','-fLsS','--max-time','24','--retry','1',url,'-o',str(p)])
 print(k,r.returncode,flush=True)
with concurrent.futures.ThreadPoolExecutor(4) as ex:list(ex.map(go,refs.items()))
