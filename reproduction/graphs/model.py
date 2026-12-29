"""Run with the .venv-graph interpreter. Network access requires explicit --live."""
import csv,json,sys,time,re,hashlib,os,requests,collections,concurrent.futures
from pathlib import Path
H=Path(__file__).resolve().parent
R=H.parents[1]
datasets=['assist09','junyi']
def rows(p):
 with open(p,encoding='utf-8-sig',newline='') as f:
    return list(csv.DictReader(f))
def dump(p,x):
 p.parent.mkdir(parents=True,exist_ok=True)
 p.write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf8')
def write(p,rows):
 p.parent.mkdir(parents=True,exist_ok=True)
 with open(p,'w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def ask(ds,stage,i,msg,tokens):
 path=H/ds/stage/f'{i:03}.json'
 body=dict(model='deepseek-flash',temperature=0,thinking={'type':'disabled'},max_tokens=tokens,messages=[dict(role='user',content=msg)])
 if path.exists():
    data=json.loads(path.read_text('utf8'))
    assert data['body']==body,str(path)
    return data['response']
 if '--live' not in sys.argv:raise ValueError('missing cache '+str(path))
 key=os.environ['DEEPSEEK_API_KEY']
 for retry in range(3):
    try:
        r=requests.post('https://api.deepseek.com/chat/completions',headers={'Authorization':'Bearer '+key},json=body,timeout=105)
        r.raise_for_status()
        j=r.json()
        assert j['choices'][0]['finish_reason']=='stop'
        j={k:j[k] for k in ['id','created','model','usage','choices']}
        dump(path,dict(body=body,response=j))
        print(stage,ds,i,j['usage']['total_tokens'],flush=True)
        return j
    except Exception as e:
        if retry==2:raise
        print(ds,stage,i,type(e).__name__,flush=True);time.sleep(3+retry*4)
def nodes(ds):
 folder=R/'data/processed'/ds
 records=rows(folder/'skills.csv')
 if ds=='junyi':
    m={x['name']:x for x in rows(R/'data/raw/junyi/junyi_Exercise_table.csv')}
    for x in records:
        a=m[x['kc']]
        x.update(label=x['kc'].replace('_',' '),source='exercise.name',topic=a['topic'],area=a['area'])
 else:
    groups=rows(folder/'skill_groups.csv')
    known={x['skills']:x['label'].strip() for x in groups if x['label'].strip() and '_' not in x['skills']}
    byfirst=collections.defaultdict(set)
    for a in groups:
        if a['label'].strip() and '_' in a['skills']:byfirst[a['skills'].split('_')[0]].add(a['label'].strip())
    assert all(names=={known[k]} for k,names in byfirst.items() if k in known)
    for x in records:
        k=x['kc'];labels=byfirst.get(k,set())
        name=known.get(k) or (list(labels)[0] if len(labels)==1 else '')
        src='single' if k in known else 'first_in_combined_inferred' if name else 'unnamed'
        x.update(label=name,source=src,topic='',area='')
 write(H/ds/'nodes.csv',records)
 return records
def gen(args):
 ds,i,part=args
 msg="""Act as a mathematics educator. Generate concise definitions of these curriculum concepts to support later inference of direct prerequisites and close similarities. Review each for correctness and distinguish related skills. Never state relations as facts solely from adjacency. Exactly one plain line per ID: K123: explanation (at most 11 words). No other output.\n"""
 msg+='\n'.join('K'+x['kid']+': '+x['label']+(' ['+x['topic']+']' if x['topic'] else '') for x in part)
 res=ask(ds,'definitions',i,msg,2500)
 s=res['choices'][0]['message']['content']
 defs={k:v.strip() for k,v in re.findall(r'^K(\d+)\s*:\s*(.+)$',s,re.M)}
 print(ds,i,'missing',[x['kid'] for x in part if x['kid'] not in defs],flush=True)
 return ds,{x['kid']:defs.get(x['kid'],'') for x in part}
def main():
 jobs=[]
 for ds in datasets:
    records=sorted((x for x in nodes(ds) if x['label']),key=lambda x:(x['area'],x['topic'],int(x['kid'])))
    print(ds,len(records),flush=True)
    jobs.extend((ds,i//45,records[i:i+45]) for i in range(0,len(records),45))
 D={ds:{} for ds in datasets}
 with concurrent.futures.ThreadPoolExecutor(6) as pool:
    for ds,m in pool.map(gen,jobs):D[ds].update(m)
 for ds in datasets:dump(H/ds/'defs.json',D[ds])
if __name__=='__main__':main()
