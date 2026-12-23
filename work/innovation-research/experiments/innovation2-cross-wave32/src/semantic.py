"""Graph-state orders for the CDF of the unchanged C2 categorical distribution."""
from collections import Counter

FEATURES = ("incidence","deficit","cross","endpoint_types","gauge","cycle",
            "recent","persistent","frontier","voltage")
STRENGTHS = {"self":(1,0),"peer":(0,1),"paired":(1,1),"self2":(2,1),"peer2":(1,2)}


def signals(graph, old, n, feature):
    degree=Counter()
    voltage=Counter()
    signed=Counter()
    neighbor=[set() for _ in range(n)]
    for (u,v,z),count in graph['edges'].items():
        degree[u]+=count
        degree[v]+=count
        neighbor[u].add(v)
        neighbor[v].add(u)
        voltage[z]+=count
        signed[z.count('o')]+=count
    peak=max(degree.values(),default=0)
    old_degree=Counter()
    for (u,v),count in old['quotient'].items():
        old_degree[u]+=count
        old_degree[v]+=count
    last=max((u for u,v in graph['quotient']),default=0)
    node={}
    for i in range(n):
        if feature=='incidence':
            node[i]=degree[i]
        elif feature=='deficit':
            node[i]=peak-degree[i]
        elif feature=='cross':
            node[i]=sum(j<i for j in neighbor[i])
        elif feature=='endpoint_types':
            node[i]=len(neighbor[i])
        elif feature=='gauge':
            node[i]=sum(z!='ooo' and i in (u,v) for u,v,z in graph['edges'])
        elif feature=='cycle':
            node[i]=degree[i]-len(neighbor[i])
        elif feature=='recent':
            node[i]=degree[i]-old_degree[i]
        elif feature=='persistent':
            node[i]=min(degree[i],old_degree[i])
        elif feature=='frontier':
            node[i]=i-last
        else:
            node[i]=sum(c*z.count('o') for (u,v,z),c in graph['edges'].items() if i in (u,v))
    def image(z):
        reversed_z=z.translate(str.maketrans('+-','-+'))
        count=voltage[z]+voltage[reversed_z] if z!=reversed_z else voltage[z]
        if feature in ('cycle','gauge'):
            return count + int(z=='ooo')
        if feature in ('incidence','deficit','cross','endpoint_types'):
            return signed[z.count('o')]
        if feature in ('recent','persistent'):
            past=sum(c for (u,v,s),c in old['edges'].items() if s in (z,reversed_z))
            return count-past if feature=='recent' else min(past,count)
        if feature=='frontier':
            return 3-z.count('o')
        return count
    return node,image


def action_order(vocab, n, receiver, others, strength):
    a,b=STRENGTHS[strength]
    own,own_voltage=receiver
    def scored(index):
        token=vocab[index]
        if token.isdecimal() and int(token)<n:
            node=int(token)
            return 0,a*own[node]+b*max(pair[0][node] for pair in others),index
        if len(token)==3 and set(token)<=set('o+-'):
            return 1,a*own_voltage(token)+b*max(pair[1](token) for pair in others),index
        return 2,0,index
    return sorted(range(len(vocab)),key=scored)
