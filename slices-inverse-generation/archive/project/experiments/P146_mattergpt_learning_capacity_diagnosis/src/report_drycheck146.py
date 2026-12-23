"""Run the report formatter on available isolated evidence without writing reports."""
from collections import Counter
import report146

items=Counter()
def document(folder,name,title,body):
    assert name.endswith(".md") and len(title)>2 and len(body)>100,(name,title,len(body))
    items[name]+=1
report146.doc=document
report146.progression()
assert len(items)>=28 and all(n==1 for n in items.values())
print("Report formatter dry-check",len(items),"sections; fine before the primary discovery table is added.")
