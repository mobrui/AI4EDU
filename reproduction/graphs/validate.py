"""No model access. Runs only AFTER edge generation. Never used by query.py or merge.py."""
from query import *
import networkx as nx
import math
def audit(ds):
 d=H/ds
 nodes=rows(d/'nodes.csv')
 v={int(r['kid']):r['kc'] for r in nodes}
 assert v=={int(r['kid']):r['kc'] for r in rows(R/'data/processed'/ds/'skills.csv')}
 P=readj(d/'prerequisite2.json');S=readj(d/'similarity.json')
 p=nx.DiGraph();p.add_nodes_from(v);p.add_edges_from(P)
 s=nx.Graph();s.add_nodes_from(v);s.add_edges_from(S)
 assert all(type(i)==int and i in v for a in P+S for i in a)
 assert nx.is_directed_acyclic_graph(p) and not nx.number_of_selfloops(s)
 assert len(p.edges)==len(P) and len(s.edges)==len(S)
 decisions=rows(d/'edge_audit.csv')
 for k,L in [('P',P),('S',S)]:
    assert sorted(L)==sorted([[int(x['src']),int(x['dst'])] for x in decisions if x['kind']==k and x['state']=='keep'])
 calls=[]
 for stage in ['definitions','extraction','query']:
    for f in sorted((d/stage).glob('*.json')):
        x=readj(f);r=x['response'];u=r['usage']
        assert u['total_tokens']==u['prompt_tokens']+u['completion_tokens']
        assert r['choices'][0]['finish_reason']=='stop'
        calls.append(dict(stage=stage,filename=f.name,model=r['model'],request_id=r['id'],created_utc_epoch=r['created'],input=u['prompt_tokens'],output=u['completion_tokens'],total=u['total_tokens'],sha256=hashlib.sha256(f.read_bytes()).hexdigest()))
 write(d/'calls.csv',calls)
 assert len(set(x['request_id'] for x in calls))==len(calls)
 print(ds,len(calls),'calls',*[sum(x[k] for x in calls) for k in ['input','output','total']])
 print(ds,collections.Counter(x['source'] for x in nodes),'isolated_named',[x['kid'] for x in nodes if x['label'] and p.degree(int(x['kid']))+s.degree(int(x['kid']))==0][:5])
 if ds=='assist09':
    checks=[
    ('P',44,74,'可解释','折扣量可以由原价乘折扣比例求出。'),
    ('P',98,99,'可解释','多步方程通常包括基本的一至两步移项、化简。'),
    ('P',9,0,'可解释','箱线图的中心位置要标出中位数。'),
    ('P',25,93,'可解释','圆柱体积用圆形底面的面积乘高。'),
    ('P',31,41,'需复核','最小公倍数可按整数倍数学习，不必先学习等值分数。'),
    ('P',25,26,'需复核','面积与周长是相关度量，前者未必需要先学。'),
    ('P',36,32,'需复核','比较小数可逐位比较，先舍入还可能改变大小关系。'),
    ('S',44,48,'可解释','同属百分数问题，未知量不同。'),
    ('S',8,9,'可解释','两者都是集中趋势统计量。'),
    ('S',83,85,'可解释','两者都属于平面等距变换。'),
    ('S',55,68,'需复核','两个独立编号具有相同名称，需确认题型是否重复。'),
    ('S',109,111,'需复核','均涉及坐标，但计算目标不同，替代练习价值未知。')]
    sample=[]
    for k,a,b,r,why in checks:
        edge=next(x for x in decisions if x['kind']==k and int(x['src'])==a and int(x['dst'])==b and x['state']=='keep')
        sample.append(dict(edge,assessment=r,note=why))
    write(d/'review.csv',sample)
    return
 lookup={name:k for k,name in v.items()}
 ann=rows(R/'data/raw/junyi/relationship_annotation_testing.csv')
 test=[]
 for r in ann:
    a=lookup.get(r['Exercise_A']);b=lookup.get(r['Exercise_B'])
    if a is None or b is None or a==b:continue
    test.append(dict(A=r['Exercise_A'],B=r['Exercise_B'],src=b,dst=a,scoreP=float(r['Prerequisite_avg']),direct=int(p.has_edge(b,a)),reachable=int(nx.has_path(p,b,a)),reverse=int(p.has_edge(a,b)),scoreS=float(r['Similarity_avg']),similar=int(s.has_edge(a,b))))
 write(d/'heldout.csv',test)
 result=[]
 for pred,score in [('direct','scoreP'),('reachable','scoreP'),('reverse','scoreP'),('similar','scoreS')]:
    hits=[r[score] for r in test if r[pred]];miss=[r[score] for r in test if not r[pred]]
    for cutoff in [6,7,8]:
        tp=sum(s>=cutoff for s in hits);fp=len(hits)-tp;fn=sum(s>=cutoff for s in miss);tn=len(miss)-fn
        result.append(dict(prediction=pred,criterion=score,threshold=cutoff,raw_rows=len(ann),mapped=len(test),mean_present=sum(hits)/len(hits) if hits else '',mean_absent=sum(miss)/len(miss) if miss else '',tp=tp,fp=fp,fn=fn,tn=tn,precision=tp/(tp+fp) if hits else '',recall=tp/(tp+fn) if tp+fn else ''))
 write(d/'metrics.csv',result)
 for r in result:
    if r['threshold']==7:print(r)
if __name__=='__main__':
 for ds in datasets:audit(ds)
 print('PASS')
