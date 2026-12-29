"""Use the joined GraphRAG index for a graph-conditioned question (KnowLP eq. 6).
Batch by overlapping communities of concept documents, retaining cross-batch neighbors."""
from model import *
def readj(p):return json.loads(p.read_text('utf8'))
def rawgraph(ds):
 V=H/ds
 chunks=readj(V/'chunks.json')
 raw=[]
 for chunk in chunks:
    n=chunk['id'];ids=set(chunk['kids'])
    j=readj(V/'extraction'/f'{n:03}.json')['response']
    parsed=readj(V/'parsed'/f'{n:03}.json')
    pmap={tuple(sorted((a,b))):attr['description'] for a,b,attr in parsed['edges']}
    for rec in j['choices'][0]['message']['content'].split('##'):
        if '"relationship"' not in rec.lower():continue
        x=rec.split('<|>')
        a,b,r,w=[v.strip(' "\n') for v in x[1:5]]
        u=int(a.upper().lstrip('K'));v=int(b.upper().lstrip('K'));k=r[0].upper()
        status='keep'
        if u not in ids or v not in ids or u==v:status='invalid'
        elif k not in 'PS' or r[1]!=':':status='untyped'
        elif k+':' not in pmap.get(tuple(sorted((a.upper(),b.upper()))),''):status='not_in_graphrag'
        raw.append(dict(chunk=n,src=u,dst=v,kind=k,reason=r,strength=w.split(')')[0],status=status))
 write(V/'raw_edges.csv',raw)
 return chunks,raw
def jobs(ds):
 chunks,raw=rawgraph(ds)
 labels={int(r['kid']):r['label'] for r in rows(H/ds/'nodes.csv') if r['label']}
 size=4 if ds=='assist09' else 2
 for m in range(0,len(chunks),size):
    group=chunks[max(0,m-1):m+size]
    ids={x for c in group for x in c['kids']}
    edges=[r for r in raw if r['status']=='keep' and r['src'] in ids and r['dst'] in ids]
    text="""Audit the following educational knowledge graph. The index may contain reversed, missing or weak relationships. Use mathematical reasoning to build a corrected graph connecting only the supplied concepts. Consider ALL nodes, including those lacking any edges. Add high confidence direct links even when omitted. Return ONLY lines in these two formats with integer IDs and strength (1-10).
A requires B ; 9
A similar B ; 8
Meaning: B needs to be learned BEFORE A. For example if 9005 is percent discount and 9008 is percentage of a number, output '9005 requires 9008 ; 9'. If 9002 is basic linear equations and 9003 is systems, '9003 requires 9002 ; 9'. Check every direction. No cycles. Prefer one or two DIRECT requirements per dependent skill (unless foundational). Skip implausible links. Also give one or two distinct close similarity links per node when justified by content, not necessarily at identical levels. Avoid generic topic-only links and duplicate lines. Do not force unrelated matches.
Nodes:\n"""
    text+='\n'.join(f'{i} {labels[i]}' for i in sorted(ids))
    text+='\nGraphRAG undirected index candidates (pair, relation description; infer the right direction yourself):\n'
    text+='\n'.join(f"{e['src']} - {e['dst']} {e['reason']}" for e in edges)
    yield ds,m//size,text,ids
def run(job):
 ds,i,msg,ids=job
 j=ask(ds,'query',i,msg,4500)
 records=[];skipped=[]
 for ln in j['choices'][0]['message']['content'].splitlines():
    if not ln.strip():continue
    r=re.fullmatch(r'(\d+)\s+(requires|similar)\s+(\d+)\s*;\s*(\d+)',ln.strip(),re.I)
    if not r:skipped.append(ln);continue
    a,t,b,w=r.groups();a,b,w=int(a),int(b),int(w)
    if a==b or a not in ids or b not in ids or not 1<=w<=10:skipped.append(ln);continue
    u,v,k=(b,a,'P') if t.lower()=='requires' else (*sorted((a,b)),'S')
    records.append(dict(query=i,src=u,dst=v,kind=k,strength=w))
 dump(H/ds/'clean_query'/f'{i:03}.json',dict(ids=sorted(ids),edges=records,skipped=skipped))
 print(ds,i,'named',len(ids),'edges',len(records),'skipped',len(skipped),flush=True)
 assert len(records)>0
if __name__=='__main__':
 with concurrent.futures.ThreadPoolExecutor(6) as pool:
    list(pool.map(run,(j for ds in datasets for j in jobs(ds))))

