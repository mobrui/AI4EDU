from query import *
import networkx as nx
def merge(ds):
 v=H/ds; nodes=rows(v/'nodes.csv')
 labels={int(r['kid']):r['label'] for r in nodes}
 links={int(r['kid']) for r in rows(R/'data/processed'/ds/'item_skills.csv')}
 ids=set(labels); named={i for i in ids if labels[i]}
 assert ids==set(range(len(labels)))
 queries=[readj(p) for p in sorted((v/'clean_query').glob('*.json'))]
 assert {k for q in queries for k in q['ids']}==named and all(not q['skipped'] for q in queries)
 base=collections.defaultdict(list)
 for r in rows(v/'raw_edges.csv'):
    if r['status']!='keep':continue
    a,b,k=int(r['src']),int(r['dst']),r['kind']
    if k=='S':a,b=sorted([a,b])
    base[(k,a,b)].append(int(r['chunk']))
 proposed=collections.defaultdict(dict)
 for q in queries:
    for e in q['edges']:
        key=(e['kind'],e['src'],e['dst'])
        scores=proposed[key];scores[e['query']]=max(e['strength'],scores.get(e['query'],0))
 def priority(k):
    qs=proposed[k]
    return (-max(qs.values()),-len(qs),-len(base[k]),k)
 p=nx.DiGraph();s=nx.Graph()
 for g in [p,s]:g.add_nodes_from(sorted(ids))
 audit=[]
 for k,a,b in sorted(proposed,key=priority):
    assert a in named and b in named and a!=b
    key=k,a,b; votes=proposed[key];w=max(votes.values());state='keep'
    if w<6:state='below_6'
    elif k=='P' and nx.has_path(p,b,a):state='cycle'
    else:(p if k=='P' else s).add_edge(a,b)
    ev='same' if base[key] else 'reverse' if base[(k,b,a)] else 'query'
    audit.append(dict(kind=k,src=a,dst=b,src_name=labels[a],dst_name=labels[b],weight=w,query_votes=json.dumps(votes),evidence=ev,matching_chunks=','.join(map(str,base[key])),state=state))
 write(v/'edge_audit.csv',audit)
 assert nx.is_directed_acyclic_graph(p)
 for g,file in [(p,'prerequisite2'),(s,'similarity')]:
    dump(v/(file+'.json'),sorted(g.edges()))
 count=lambda g,z:sum(1 for i in z if g.degree(i)>0)
 both=nx.compose(p.to_undirected(),s)
 report=dict(total=len(ids),observed=len(links),named=len(named),definitions=sum(bool(x) for x in readj(v/'defs.json').values()),extraction=collections.Counter(x['status'] for x in rows(v/'raw_edges.csv')),queries=len(queries),selection=collections.Counter(x['state'] for x in audit),evidence=collections.Counter(x['evidence'] for x in audit if x['state']=='keep'),prerequisite=len(p.edges),similarity=len(s.edges),DAG=True,coverage={k:dict(total=count(g,ids),observed=count(g,links),isolates=sorted(nx.isolates(g)),largest_component=max(map(len,nx.connected_components(g.to_undirected())))) for k,g in [('P',p),('S',s),('either',both)]})
 dump(v/'summary.json',report)
 print(ds,{k:d for k,d in report.items() if k!='coverage'},{k:(z['total'],z['observed']) for k,z in report['coverage'].items()})
 return p,s
if __name__=='__main__':
 for ds in datasets:merge(ds)
