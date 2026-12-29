"""Add evidence-based edges without reading test outcomes or calling an API."""
from pathlib import Path
import csv,json,networkx as nx,duckdb,itertools,collections
root=Path(__file__).resolve().parent
base=root.parent
def read(p):return json.loads(p.read_text('utf8'))
def rows(p):return list(csv.DictReader(p.open(encoding='utf-8-sig')))
for ds in ['assist09','junyi']:
 src=base/'reproduction/graphs'/ds
 dest=root/'expanded/graphs'/ds
 dest.mkdir(parents=True,exist_ok=True)
 ids=set(read(base/'reproduction/inputs'/ds/'supported.json'))
 nodes=rows(src/'nodes.csv')
 names={int(x['kid']):x['label'] or x['kc'] for x in nodes}
 ks={x['kc']:int(x['kid']) for x in nodes}
 p=nx.DiGraph();s=nx.Graph()
 for g,file in ((p,'prerequisite2'),(s,'similarity')):
    g.add_nodes_from(sorted(ids))
    g.add_edges_from((a,b) for a,b in read(src/(file+'.json')) if a in ids and b in ids)
 def stats():return dict(P=p.number_of_edges(),S=s.number_of_edges(),isolated=sum(not p.degree(i) and not s.degree(i) for i in ids))
 before=stats();audit=[]
 def add(a,b,kind,source):
    if a not in ids or b not in ids or a==b:return
    g=p if kind=='P' else s
    if g.has_edge(a,b):return
    status='cycle' if kind=='P' and nx.has_path(p,b,a) else 'added'
    if status=='added':g.add_edge(a,b)
    audit.append([kind,a,b,names[a],names[b],source,status])
 for x in rows(src/'raw_edges.csv'):
    if x['status']=='keep' and x['kind']=='S' and int(x['strength'])>=7:add(int(x['src']),int(x['dst']),'S','DeepSeek:'+x['reason'])
 if ds=='junyi':
    for r in rows(base/'data/raw/junyi/junyi_Exercise_table.csv'):
        for prev in r['prerequisites'].split(','):
            add(ks.get(prev.strip()),ks.get(r['name']),'P','Junyi prerequisites')
 else:
    srcdata=(base/'data/processed'/ds).as_posix()
    db=duckdb.connect()
    pairs=db.execute(f"""with q as (select distinct qid from '{srcdata}/events.parquet' where part='kt'),
    links as (select distinct kid,qid from '{srcdata}/item_skills.csv' join q using(qid))
    select a.kid,b.kid,count(*) from links a join links b using(qid) where a.kid<b.kid
    group by 1,2 having count(*)>=5 order by 3 desc,1,2""").fetchall()
    for a,b,n in pairs:
        if not p.has_edge(a,b) and not p.has_edge(b,a):add(a,b,'S',f'KT shared items: {n}')
 assert nx.is_directed_acyclic_graph(p)
 for g,file in ((p,'prerequisite2'),(s,'similarity')):
    (dest/(file+'.json')).write_text(json.dumps(list(g.edges())),encoding='utf8')
 with (dest/'edges.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f);w.writerow(['kind','from','to','source_name','target_name','evidence','status']);w.writerows(audit)
 report=dict(before=before,after=stats(),cycles=sum(r[-1]=='cycle' for r in audit))
 print(ds,report)
 (dest/'summary.json').write_text(json.dumps(report,indent=2))
