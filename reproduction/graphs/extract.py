import asyncio, tiktoken
from types import SimpleNamespace
from model import *
from graphrag.index.graph.extractors.graph.graph_extractor import GraphExtractor
promptfile=R/'third_party/KnowLP/EDU-graphRAG/ragtest/prompts-computer/entity_extraction.txt'
prompt=promptfile.read_text('utf8')
encoding=tiktoken.get_encoding('cl100k_base')
def tok(x):return len(encoding.encode(x))
control="""Use only the exact K-number IDs as entity names. Extract DIRECT mathematical prerequisites and close similarities. Prefix relationship descriptions P: for source prerequisite of target, or S: for similar. Include both types where justified. A pair may have both. Aim for 1-2 strong relations per concept, no forced links, no cycles. Use 1-10 strengths, <=7 words per description. No parentheses inside descriptions."""
def batches(ds):
 records=rows(H/ds/'nodes.csv')
 defs=json.loads((H/ds/'defs.json').read_text('utf8'))
 named={int(x['kid']):x for x in records if x['label']}
 text={i:f"{i}. **K{i}** {x['label']}. {defs[str(i)]}".strip() for i,x in named.items()}
 if ds=='junyi':
    parts=[sorted(named,key=lambda i:(named[i]['area'],named[i]['topic'],named[i]['label']))];cap=800
 else:
    parts=[[0,1,2,3,4,5,6,7,8,9,11,12,13,14,67,30,44,48,75,117],
           [15,16,17,18,19,20,23,27,28,29,49,50,83,84,85,100,111,117],
           [21,22,23,25,26,27,28,29,50,86,87,88,89,90,91,92,93,94,95],
           [30,31,32,33,36,38,39,41,42,44,48,49,51,74,75,76,78,80,82],
           [3,34,36,37,41,45,46,52,53,54,55,56,68,79,81,96,97,101,120],
           [46,56,58,69,70,71,96,97,98,99,110,112,113,114,115,116,119,120],
           [4,6,58,71,76,98,103,104,105,106,107,108,109,111,113,114,117,122]];cap=600
 out=[]
 for seq in parts:
    acc=[]
    for i in seq:
        if tok('\n'.join(text[k] for k in acc+[i]))>cap:
            out.append(acc);prev=acc;acc=[]
            for j in reversed(prev):
                if tok('\n'.join(text[k] for k in [j]+acc))>60:break
                acc.insert(0,j)
        acc.append(i)
    if acc:out.append(acc)
 assert {i for part in out for i in part}==set(named)
 jobs=[]
 for j,part in enumerate(out):
    doc='\n'.join(text[k] for k in part)
    assert tok(doc)<=cap
    jobs.append((ds,j,part,doc))
 dump(H/ds/'chunks.json',[{'id':i,'kids':part,'tokens':tok(doc),'text':doc} for _,i,part,doc in jobs])
 return jobs
async def run():
 sem=asyncio.Semaphore(6)
 async def one(ds,i,part,doc):
    async def live(t,variables):
        assert t==prompt
        j=await asyncio.to_thread(ask,ds,'extraction',i,t.format(**variables),5500)
        return SimpleNamespace(output=j['choices'][0]['message']['content'])
    async with sem:
        extract=GraphExtractor(llm_invoker=live,prompt=prompt,max_gleanings=0)
        g=(await extract([doc+'\n'+control],{'entity_types':['CONCEPT']})).output
        assert len(g.edges)>0,(ds,i)
        dump(H/ds/'parsed'/f'{i:03}.json',dict(nodes=list(g.nodes),edges=list(g.edges(data=True))))
 jobs=sum([batches(ds) for ds in datasets],[])
 print('batches',len(jobs),flush=True)
 tasks=await asyncio.gather(*(one(*x) for x in jobs),return_exceptions=True)
 for x,v in zip(jobs,tasks):
    if v:print(x[:2],type(v).__name__,str(v)[:100])
 assert not any(tasks)
if __name__=='__main__':asyncio.run(run())
